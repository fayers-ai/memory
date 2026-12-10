"""Tests for the memory tool-call tracker."""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
import json
import os
import time
from types import SimpleNamespace

from cline_hooks.core.state import STATE_TTL_SECONDS, set_hook_context
import pytest

from mcp_memory.hooks import tracker


def _rewound(record: Callable[[], object]) -> None:
    """Record state at one point in the context, then rewind past that point."""
    set_hook_context("t1", "a1", ["a1"])
    record()
    set_hook_context("t1", "a2", ["a2"])


class TestContextAnchors:
    @pytest.mark.parametrize(
        ("record", "recorded"),
        [
            (lambda: tracker.increment("t1", 10), lambda: tracker.should_block("t1")),
            (lambda: tracker.tick_turn("t1"), lambda: tracker.tick_turn("t1", 0) > 0),
            (lambda: tracker.mark_flag("t1", "wide"), lambda: tracker.has_flag("t1", "wide")),
            (
                lambda: tracker.take_unseen("t1", "recalled", ["h1"], 1),
                lambda: not tracker.take_unseen("t1", "recalled", ["h1"], 1),
            ),
        ],
        ids=["count", "turn", "flag", "seen"],
    )
    def test_context_state_is_forgotten_once_its_anchor_leaves_the_context(
        self, record: Callable[[], object], recorded: Callable[[], bool]
    ) -> None:
        _rewound(record)
        assert not recorded()

    def test_the_window_changes_once_its_anchor_leaves_the_context(self) -> None:
        set_hook_context("t1", "a1", ["a1"])
        window = tracker.get_window("t1")
        assert tracker.get_window("t1") == window
        set_hook_context("t1", "a2", ["a2"])
        assert tracker.get_window("t1") != window

    @pytest.mark.parametrize(
        ("record", "recorded"),
        [
            (lambda: tracker.set_scope("t1", "repo-a"), lambda: tracker.get_scope("t1") == "repo-a"),
            (lambda: tracker.mark_flag("t1", "wrote", per_session=True), lambda: tracker.has_flag("t1", "wrote")),
            (lambda: tracker.mark_edited("t1"), lambda: tracker.has_edited("t1")),
            (lambda: tracker.claim_edit_path("t1", "a.py"), lambda: not tracker.claim_edit_path("t1", "b.py")),
            (
                lambda: tracker.mark_scope_blocked("t1", "repo-a"),
                lambda: tracker.has_scope_blocked("t1", "repo-a"),
            ),
        ],
        ids=["scope", "session_flag", "edited", "edit_path", "scope_blocked"],
    )
    def test_session_state_survives_a_rewind_past_it(
        self, record: Callable[[], object], recorded: Callable[[], bool]
    ) -> None:
        _rewound(record)
        assert recorded()


class TestIncrement:
    def test_default_amount_adds_one(self) -> None:
        assert tracker.increment("t1") == 1
        assert tracker.increment("t1") == 2

    def test_fractional_amount_accumulates(self) -> None:
        assert tracker.increment("t1", 0.25) == 0.25
        assert tracker.increment("t1", 0.25) == 0.5

    def test_concurrent_increments_do_not_lose_updates(self) -> None:
        call_count = 50
        with ThreadPoolExecutor(max_workers=10) as executor:
            list(executor.map(lambda _: tracker.increment("t1"), range(call_count)))
        assert tracker.should_block("t1", threshold=call_count) is True


class TestShouldBlock:
    def test_below_threshold_does_not_block(self) -> None:
        for _ in range(tracker._MEMORY_BLOCK_THRESHOLD - 1):
            tracker.increment("t1")
        assert tracker.should_block("t1") is False

    def test_fractional_counter_blocks_at_threshold(self) -> None:
        for _ in range(tracker._MEMORY_BLOCK_THRESHOLD * 4):
            tracker.increment("t1", 0.25)
        assert tracker.should_block("t1") is True

    def test_fractional_counter_below_threshold_does_not_block(self) -> None:
        for _ in range(tracker._MEMORY_BLOCK_THRESHOLD * 4 - 1):
            tracker.increment("t1", 0.25)
        assert tracker.should_block("t1") is False


class TestShouldWarn:
    def test_warns_from_the_soft_threshold_but_not_before(self) -> None:
        assert tracker._MEMORY_WARN_THRESHOLD < tracker._MEMORY_BLOCK_THRESHOLD
        for _ in range(int(tracker._MEMORY_WARN_THRESHOLD) - 1):
            tracker.increment("t1")
        assert tracker.should_warn("t1") is False
        tracker.increment("t1")
        assert tracker.should_warn("t1") is True


class TestReset:
    def test_reset_zeroes_counter(self) -> None:
        for _ in range(tracker._MEMORY_BLOCK_THRESHOLD):
            tracker.increment("t1")
        tracker.reset("t1")
        assert tracker.should_block("t1") is False


class TestScope:
    def test_scope_round_trips_per_task(self) -> None:
        tracker.set_scope("t1", "repo-a")
        assert tracker.get_scope("t1") == "repo-a"
        assert tracker.get_scope("t2") is None


class TestPrune:
    def test_write_drops_sessions_older_than_the_ttl(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(tracker, "time", SimpleNamespace(time=lambda: 1000.0))
        tracker.set_scope("t1:agent-a", "repo-a")
        tracker.mark_edited("t2")
        monkeypatch.setattr(tracker, "time", SimpleNamespace(time=lambda: 1000.0 + STATE_TTL_SECONDS))
        tracker.mark_edited("t2")
        assert tracker.get_scope("t1:agent-a") is None
        assert tracker.has_edited("t2") is True

    def test_write_drops_keys_no_session_owns(self) -> None:
        tracker._state_path().parent.mkdir(parents=True, exist_ok=True)
        tracker._state_path().write_text(json.dumps({"t1:reminder_chance": 0.0, "t1:turn": 0}))
        tracker.set_scope("t2", "repo-a")
        assert set(tracker._read()) == {"t2:scope", "t2:touched"}


class TestContextShards:
    def test_each_session_writes_its_own_context_file(self) -> None:
        tracker.increment("t1")
        tracker.increment("t1:agent-a")
        tracker.increment("t2")
        shards = {path.name: json.loads(path.read_text())["entries"] for path in tracker._context_dir().glob("*.json")}
        assert sorted(sorted(entries) for entries in shards.values()) == [["t1", "t1:agent-a"], ["t2"]]

    def test_new_session_deletes_the_shared_file_and_files_idle_past_the_ttl(self) -> None:
        tracker.increment("t1")
        (stale,) = tracker._context_dir().glob("*.json")
        idle = time.time() - STATE_TTL_SECONDS - 1
        os.utime(stale, (idle, idle))
        legacy = tracker._legacy_context_path()
        legacy.write_text("{}")
        tracker.increment("t2")
        assert not stale.exists()
        assert not legacy.exists()

    def test_a_context_file_keeps_only_its_newest_entries(self) -> None:
        keys = [f"t1:agent-{index}" for index in range(tracker._MAX_CONTEXT_ENTRIES + 1)]
        for key in keys:
            tracker.increment(key)
        (shard,) = tracker._context_dir().glob("*.json")
        entries = json.loads(shard.read_text())["entries"]
        assert len(entries) == tracker._MAX_CONTEXT_ENTRIES
        assert keys[0] not in entries
        assert keys[1] in entries

    def test_state_holding_a_field_the_tracker_dropped_still_remembers_what_it_took(self) -> None:
        set_hook_context("t1", "a1", ["a1"])
        tracker.tick_turn("t1")
        (shard,) = tracker._context_dir().glob("*.json")
        data = json.loads(shard.read_text())
        data["entries"]["t1"]["_layers"][0]["set"]["prompt"] = "an old prompt"
        shard.write_text(json.dumps(data))
        set_hook_context("t1", "a2", ["a1", "a2"])
        assert tracker.take_unseen("t1", "recalled", ["h1"], 1) == ["h1"]
        set_hook_context("t1", "a3", ["a1", "a2", "a3"])
        assert tracker.take_unseen("t1", "recalled", ["h1"], 1) == []

    def test_an_entry_keeps_only_its_newest_layers(self) -> None:
        anchors: list[str] = []
        for index in range(tracker._MAX_CONTEXT_LAYERS + 1):
            anchors.append(f"a{index}")
            set_hook_context("t1", anchors[-1], anchors)
            tracker.increment("t1")
        (shard,) = tracker._context_dir().glob("*.json")
        layers = json.loads(shard.read_text())["entries"]["t1"]["_layers"]
        assert [layer["anchor"] for layer in layers] == anchors[1:]


class TestClear:
    def test_clear_removes_scope_blocked_entry(self) -> None:
        tracker.mark_scope_blocked("t1", "some-project")
        tracker.clear("t1")
        assert tracker.has_scope_blocked("t1", "some-project") is False

    def test_clear_removes_agent_scoped_entries(self) -> None:
        tracker.mark_scope_blocked("t1:agent-a", "some-project")
        tracker.clear("t1")
        assert tracker.has_scope_blocked("t1:agent-a", "some-project") is False

    def test_clear_removes_scope(self) -> None:
        tracker.set_scope("t1", "repo-a")
        tracker.clear("t1")
        assert tracker.get_scope("t1") is None
