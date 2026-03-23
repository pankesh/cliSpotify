"""
macOS AppleScript bridge for Spotify local playback control.

All operations use `osascript` subprocess — no external dependencies required.
Returns plain Python dicts/primitives for easy JSON serialization.
"""

import subprocess


def _run(script: str) -> str:
    """Execute an AppleScript and return its stdout string."""
    result = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"AppleScript error: {result.stderr.strip()}")
    return result.stdout.strip()


def _run_with_args(script_body: str, *args: str) -> str:
    """Execute an AppleScript that receives data via argv, avoiding string injection."""
    script = "on run argv\n" + script_body + "\nend run"
    result = subprocess.run(
        ["osascript", "-e", script, "--"] + list(args),
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"AppleScript error: {result.stderr.strip()}")
    return result.stdout.strip()


def _bool(val: str) -> bool:
    return val.strip().lower() == "true"


# ---------------------------------------------------------------------------
# Read state
# ---------------------------------------------------------------------------

def get_player_state() -> dict:
    """Return current player state dict."""
    script = """
tell application "Spotify"
    set s to player state as string
    set v to sound volume
    set p to player position
    set sh to shuffling as string
    set re to repeating as string
    return s & "|" & v & "|" & p & "|" & sh & "|" & re
end tell
"""
    raw = _run(script)
    parts = raw.split("|")
    return {
        "state": parts[0],
        "volume": int(parts[1]),
        "position_sec": float(parts[2]),
        "shuffling": _bool(parts[3]),
        "repeating": _bool(parts[4]),
    }


def get_current_track() -> dict:
    """Return current track metadata dict. Returns {} if no track loaded."""
    script = """
tell application "Spotify"
    try
        set t to current track
        set tname to name of t
        set tartist to artist of t
        set talbum to album of t
        set tid to id of t
        set tdur to duration of t
        set turl to spotify url of t
        set tart to artwork url of t
        set tnum to track number of t
        set tstar to starred of t as string
        set sep to (ASCII character 1)
        return tname & sep & tartist & sep & talbum & sep & tid & sep & tdur & sep & turl & sep & tart & sep & tnum & sep & tstar
    on error
        return ""
    end try
end tell
"""
    raw = _run(script)
    if not raw:
        return {}
    parts = raw.split("\x01")
    return {
        "name": parts[0] if len(parts) > 0 else "",
        "artist": parts[1] if len(parts) > 1 else "",
        "album": parts[2] if len(parts) > 2 else "",
        "id": parts[3] if len(parts) > 3 else "",
        "duration_ms": int(parts[4]) if len(parts) > 4 and parts[4].strip() else 0,
        "spotify_url": parts[5] if len(parts) > 5 else "",
        "artwork_url": parts[6] if len(parts) > 6 else "",
        "track_number": int(parts[7]) if len(parts) > 7 and parts[7].strip() else 0,
        "starred": _bool(parts[8]) if len(parts) > 8 else False,
    }


def get_full_status() -> dict:
    """Return combined player state + current track."""
    state = get_player_state()
    track = get_current_track()
    return {**state, "track": track}


# ---------------------------------------------------------------------------
# Playback control
# ---------------------------------------------------------------------------

def play() -> None:
    _run('tell application "Spotify" to play')


def pause() -> None:
    _run('tell application "Spotify" to pause')


def play_pause() -> None:
    _run('tell application "Spotify" to playpause')


def next_track() -> None:
    _run('tell application "Spotify" to next track')


def previous_track() -> None:
    _run('tell application "Spotify" to previous track')


def _wait_until_ready(timeout: int = 15) -> None:
    """Wait for Spotify to launch and reach a usable state."""
    import time
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            state = _run('tell application "Spotify" to get player state as string')
            if state.strip() in ("playing", "paused", "stopped"):
                return
        except RuntimeError:
            pass
        time.sleep(0.5)
    raise RuntimeError("Spotify did not become ready in time")


def play_uri(uri: str) -> None:
    """Play a Spotify URI (track, album, playlist, artist).
    Launches Spotify if it is not already running.
    """
    _run_with_args('tell application "Spotify" to play track (item 1 of argv)', uri)


def set_volume(level: int) -> None:
    """Set volume 0–100."""
    level = max(0, min(100, int(level)))
    _run(f'tell application "Spotify" to set sound volume to {level}')


def set_position(seconds: float) -> None:
    """Seek to position in seconds."""
    _run(f'tell application "Spotify" to set player position to {seconds}')


def set_shuffling(enabled: bool) -> None:
    val = "true" if enabled else "false"
    _run(f'tell application "Spotify" to set shuffling to {val}')


def set_repeating(enabled: bool) -> None:
    val = "true" if enabled else "false"
    _run(f'tell application "Spotify" to set repeating to {val}')


def is_running() -> bool:
    """Check if Spotify.app is currently running."""
    script = """
tell application "System Events"
    return (count of (every process whose name is "Spotify")) > 0
end tell
"""
    try:
        result = _run(script)
        return result.strip().lower() == "true"
    except Exception:
        return False


def launch() -> None:
    """Launch Spotify if not running."""
    _run('tell application "Spotify" to activate')
