"""systemd socket unit helpers."""

from __future__ import annotations

import subprocess


def render_socket(description: str, port: str) -> str:
    """Render the systemd socket unit that keeps the port open while the service restarts."""
    return (
        "[Unit]\n"
        f"Description={description} socket\n\n"
        "[Socket]\n"
        f"ListenStream=127.0.0.1:{port}\n\n"
        "[Install]\n"
        "WantedBy=sockets.target\n"
    )


def start(service: str, socket_name: str) -> None:
    """Reload systemd, then restart the socket before the service so a changed port applies."""
    subprocess.run(["sudo", "systemctl", "daemon-reload"], check=True)
    subprocess.run(["sudo", "systemctl", "stop", service], check=True)
    subprocess.run(["sudo", "systemctl", "enable", "--now", socket_name], check=True)
    subprocess.run(["sudo", "systemctl", "restart", socket_name], check=True)
    subprocess.run(["sudo", "systemctl", "enable", "--now", service], check=True)
