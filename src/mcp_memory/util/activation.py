"""Adopt listening sockets opened by systemd or launchd, so a restart keeps the port open."""

from __future__ import annotations

from collections.abc import Callable, MutableMapping
import ctypes
import ctypes.util
import os
import platform
import socket

_SYSTEMD_FIRST_FD = 3
_LAUNCHD_SOCKET_NAME = "Listeners"


def _launchd_fds() -> list[int]:
    """Return the sockets launchd opened for this job, or none when it did not start the job."""
    lib = ctypes.CDLL(ctypes.util.find_library("System") or "libSystem.dylib")
    fds = ctypes.POINTER(ctypes.c_int)()
    count = ctypes.c_size_t()
    if lib.launch_activate_socket(_LAUNCHD_SOCKET_NAME.encode(), ctypes.byref(fds), ctypes.byref(count)) != 0:
        return []
    result = [fds[i] for i in range(count.value)]
    ctypes.CDLL(None).free(fds)
    return result


def inherited_sockets(
    env: MutableMapping[str, str] | None = None,
    *,
    first_fd: int = _SYSTEMD_FIRST_FD,
    system: str | None = None,
    launch: Callable[[], list[int]] = _launchd_fds,
) -> list[socket.socket]:
    """Return listening sockets the service manager passed in, or an empty list when started without activation."""
    env = os.environ if env is None else env
    if (system or platform.system()) == "Darwin":
        fds = launch()
    else:
        fds = []
        if env.get("LISTEN_PID") == str(os.getpid()):
            fds = list(range(first_fd, first_fd + int(env.get("LISTEN_FDS", "0"))))
        for key in ("LISTEN_PID", "LISTEN_FDS", "LISTEN_FDNAMES"):
            env.pop(key, None)
    return [socket.socket(fileno=fd) for fd in fds]
