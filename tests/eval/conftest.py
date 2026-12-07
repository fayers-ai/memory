"""Fixtures shared by the eval tests."""

from __future__ import annotations

import dataclasses
import shutil
from typing import TYPE_CHECKING

import pytest

from mcp_memory.storage import open_writable

from .eval_fixture import _build_populated_fixture

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from .eval_fixture import EvalFixture


@pytest.fixture(scope="session")
def _populated_template(tmp_path_factory: pytest.TempPathFactory) -> EvalFixture:
    """The full populated fixture, built once per worker for tests to copy."""
    built = _build_populated_fixture(open_writable(tmp_path_factory.mktemp("populated") / "populated.db"))
    built.db.connection.close()
    return built


@pytest.fixture(scope="session")
def populated_copy(_populated_template: EvalFixture) -> Callable[[Path], EvalFixture]:
    """Return a function that copies the full populated fixture to a path and opens it."""

    def make(path: Path) -> EvalFixture:
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(_populated_template.path, path)
        return dataclasses.replace(_populated_template, db=open_writable(path), path=path)

    return make
