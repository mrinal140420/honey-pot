"""
Cowrie event type mapping.

Maps real Cowrie event IDs to internal normalised event types.
Only genuine Cowrie event IDs are present here – no invented fields.
Reference: https://cowrie.readthedocs.io/en/latest/events.html
"""

from __future__ import annotations

# Cowrie event ID → internal normalised type
COWRIE_EVENT_MAP: dict[str, str] = {
    # Authentication
    "cowrie.login.success": "login_success",
    "cowrie.login.failed": "login_failed",
    # Session lifecycle
    "cowrie.session.connect": "session_connect",
    "cowrie.session.closed": "session_closed",
    # Command execution
    "cowrie.command.input": "command_input",
    "cowrie.command.failed": "command_failed",
    # File activity
    "cowrie.session.file_download": "file_download",
    "cowrie.session.file_download.failed": "file_download_failed",
    "cowrie.session.file_upload": "file_upload",
    # Terminal / interaction
    "cowrie.client.version": "client_version",
    "cowrie.client.kex": "client_kex",
    "cowrie.client.size": "client_size",
    "cowrie.client.var": "client_var",
    "cowrie.direct-tcpip.request": "direct_tcpip_request",
    "cowrie.direct-tcpip.data": "direct_tcpip_data",
    "cowrie.log.closed": "log_closed",
}


def map_event_type(cowrie_event_id: str) -> str:
    """Return the normalised event type for a given Cowrie eventid."""
    return COWRIE_EVENT_MAP.get(cowrie_event_id, cowrie_event_id)
