"""
Playback control — wraps both the AppleScript bridge (local, always available)
and the Spotify Web API (for queue management, device switching).
"""

from cli_anything.spotify.core import applescript as _as
from cli_anything.spotify.core.auth import get_client


def status() -> dict:
    """Full playback status including track info."""
    return _as.get_full_status()


def play(uri: str = None) -> dict:
    """Play (optionally a specific URI)."""
    if uri:
        _as.play_uri(uri)
    else:
        _as.play()
    return {"action": "play", "uri": uri}


def pause() -> dict:
    """Pause playback."""
    _as.pause()
    return {"action": "pause"}


def toggle() -> dict:
    """Toggle play/pause."""
    _as.play_pause()
    state = _as.get_player_state()
    return {"action": "toggle", "new_state": state["state"]}


def next_track() -> dict:
    """Skip to next track."""
    _as.next_track()
    return {"action": "next"}


def previous_track() -> dict:
    """Go to previous track."""
    _as.previous_track()
    return {"action": "previous"}


def set_volume(level: int) -> dict:
    """Set volume 0–100."""
    _as.set_volume(level)
    return {"action": "volume", "level": level}


def seek(seconds: float) -> dict:
    """Seek to position in seconds."""
    _as.set_position(seconds)
    return {"action": "seek", "position_sec": seconds}


def set_shuffle(enabled: bool) -> dict:
    """Enable or disable shuffle."""
    _as.set_shuffling(enabled)
    return {"action": "shuffle", "enabled": enabled}


def set_repeat(enabled: bool) -> dict:
    """Enable or disable repeat."""
    _as.set_repeating(enabled)
    return {"action": "repeat", "enabled": enabled}


def add_to_queue(uri: str) -> dict:
    """
    Add a track URI to the playback queue via Web API.
    Requires authentication.
    """
    sp = get_client()

    # Find an active device
    devices = sp.devices()
    device_id = None
    used_fallback = False
    for d in devices.get("devices", []):
        if d.get("is_active"):
            device_id = d["id"]
            break
    if not device_id and devices.get("devices"):
        device_id = devices["devices"][0]["id"]
        used_fallback = True

    sp.add_to_queue(uri, device_id=device_id)
    result = {"action": "queue_add", "uri": uri}
    if used_fallback and device_id:
        result["device_id"] = device_id
        result["note"] = "No active device found; queued to first available device"
    return result


def get_devices() -> list:
    """List available Spotify Connect devices."""
    sp = get_client()
    devices = sp.devices()
    return [
        {
            "id": d["id"],
            "name": d["name"],
            "type": d["type"],
            "is_active": d["is_active"],
            "volume": d.get("volume_percent"),
        }
        for d in devices.get("devices", [])
    ]


def transfer_playback(device_id: str) -> dict:
    """Transfer playback to a different device."""
    sp = get_client()
    sp.transfer_playback(device_id, force_play=True)
    return {"action": "transfer", "device_id": device_id}
