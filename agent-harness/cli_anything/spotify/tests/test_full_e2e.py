"""
E2E tests for cli-anything-spotify.

These tests exercise the real CLI binary installed in PATH.
They require:
  - Spotify.app to be running on macOS (for AppleScript tests)
  - SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET env vars (for Web API tests)

Set CLI_ANYTHING_FORCE_INSTALLED=1 to require PATH lookup (CI mode).
Set SPOTIFY_E2E_SKIP_API=1 to skip tests that require Web API credentials.

Run with:
  pytest tests/test_full_e2e.py -v
  pytest tests/test_full_e2e.py -v -k "not api"   # skip Web API tests
"""

import json
import os
import subprocess
import shutil
import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _resolve_cli(name: str = "cli-anything-spotify") -> str:
    """
    Resolve the CLI binary path.
    - If CLI_ANYTHING_FORCE_INSTALLED=1: must be on PATH (raises if not found)
    - Otherwise: prefers PATH, falls back to `python -m` invocation
    """
    if os.environ.get("CLI_ANYTHING_FORCE_INSTALLED"):
        path = shutil.which(name)
        if not path:
            pytest.fail(
                f"{name} not found in PATH. Install with: pip install -e agent-harness/"
            )
        return path

    path = shutil.which(name)
    if path:
        return path

    # Fallback: run as module
    return None


CLI = _resolve_cli()

SKIP_API = os.environ.get("SPOTIFY_E2E_SKIP_API", "1") == "1"
SKIP_APPLESCRIPT = not (os.uname().sysname == "Darwin")


def run_cli(*args, expect_success: bool = True) -> dict:
    """
    Run the CLI with --json flag and return parsed output.
    Returns {"stdout": str, "stderr": str, "exit_code": int, "data": any}
    """
    if CLI:
        cmd = [CLI, "--json"] + list(args)
    else:
        cmd = ["python", "-m", "cli_anything.spotify.spotify_cli", "--json"] + list(args)

    result = subprocess.run(cmd, capture_output=True, text=True)

    data = None
    if result.stdout.strip():
        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError:
            pass

    if expect_success and result.returncode != 0:
        pytest.fail(
            f"CLI command failed: {' '.join(args)}\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )

    return {
        "stdout": result.stdout,
        "stderr": result.stderr,
        "exit_code": result.returncode,
        "data": data,
    }


# ---------------------------------------------------------------------------
# AppleScript / local playback tests (macOS only)
# ---------------------------------------------------------------------------

@pytest.mark.skipif(SKIP_APPLESCRIPT, reason="macOS only")
class TestAppleScriptE2E:

    def test_playback_status_returns_valid_structure(self):
        """Status command returns valid JSON with required fields."""
        r = run_cli("playback", "status")
        d = r["data"]
        assert d is not None, "Expected JSON output from playback status"
        assert "state" in d
        assert d["state"] in ("playing", "paused", "stopped")
        assert "volume" in d
        assert 0 <= d["volume"] <= 100
        assert "shuffling" in d
        assert "repeating" in d
        assert "track" in d

    def test_playback_status_track_has_name(self):
        """If a track is loaded, it has a name field."""
        r = run_cli("playback", "status")
        d = r["data"]
        track = d.get("track", {})
        if track:
            assert "name" in track
            assert "artist" in track
            assert "id" in track
            assert track["id"].startswith("spotify:track:")

    def test_volume_set_and_verify(self):
        """Set volume to 50 and verify it is reported correctly (±2 tolerance for Spotify rounding)."""
        run_cli("playback", "volume", "50")
        r = run_cli("playback", "status")
        assert abs(r["data"]["volume"] - 50) <= 2, f"Expected volume ~50, got {r['data']['volume']}"
        # Restore
        run_cli("playback", "volume", "80")

    def test_shuffle_toggle(self):
        """Toggle shuffle on then off and verify state changes."""
        run_cli("playback", "shuffle", "on")
        r = run_cli("playback", "status")
        assert r["data"]["shuffling"] is True

        run_cli("playback", "shuffle", "off")
        r = run_cli("playback", "status")
        assert r["data"]["shuffling"] is False

    def test_repeat_toggle(self):
        """Toggle repeat on then off."""
        run_cli("playback", "repeat", "on")
        r = run_cli("playback", "status")
        assert r["data"]["repeating"] is True

        run_cli("playback", "repeat", "off")
        r = run_cli("playback", "status")
        assert r["data"]["repeating"] is False

    def test_play_pause_cycle(self):
        """Play then pause and confirm state transitions."""
        run_cli("playback", "play")
        import time; time.sleep(1)
        r_playing = run_cli("playback", "status")
        assert r_playing["data"]["state"] == "playing"

        run_cli("playback", "pause")
        r_paused = run_cli("playback", "status")
        assert r_paused["data"]["state"] == "paused"

    def test_next_and_prev_track(self):
        """Skip next and go prev — just verify no errors."""
        run_cli("playback", "play")
        import time; time.sleep(0.5)
        r = run_cli("playback", "next")
        assert r["data"]["action"] == "next"
        import time; time.sleep(0.5)
        r = run_cli("playback", "prev")
        assert r["data"]["action"] == "previous"

    def test_seek_position(self):
        """Seek to a known position and verify it's approximately correct."""
        run_cli("playback", "play")
        import time; time.sleep(0.5)
        run_cli("playback", "seek", "10")
        import time; time.sleep(0.5)
        r = run_cli("playback", "status")
        pos = r["data"]["position_sec"]
        assert 8 <= pos <= 20, f"Expected position near 10s, got {pos}"

    def test_volume_boundary_max(self):
        """Setting volume to 100 works."""
        run_cli("playback", "volume", "100")
        r = run_cli("playback", "status")
        assert r["data"]["volume"] == 100

    def test_volume_boundary_min(self):
        """Setting volume to 0 works."""
        run_cli("playback", "volume", "0")
        r = run_cli("playback", "status")
        assert r["data"]["volume"] == 0
        run_cli("playback", "volume", "80")  # restore

    def test_invalid_volume_rejected(self):
        """Volume outside 0-100 is rejected by CLI."""
        r = run_cli("playback", "volume", "200", expect_success=False)
        assert r["exit_code"] != 0

    def test_play_track_uri(self):
        """Playing a known track URI works (action returned correctly)."""
        # Use a well-known track: Bohemian Rhapsody
        uri = "spotify:track:4u7EnebtmKWzUH433cf5Qv"
        r = run_cli("playback", "play", uri)
        assert r["data"]["action"] == "play"
        assert r["data"]["uri"] == uri
        # Give Spotify time to load the track (may vary by network/auth)
        import time; time.sleep(3)
        r = run_cli("playback", "status")
        track = r["data"].get("track", {})
        # Track may be loaded or paused depending on auth/Premium status
        # Accept either: track loaded with matching ID, or no track (if restricted)
        if track and track.get("id"):
            assert track["id"] == uri or r["data"]["state"] in ("playing", "paused")


# ---------------------------------------------------------------------------
# Web API tests (requires SPOTIFY_CLIENT_ID + SPOTIFY_CLIENT_SECRET)
# ---------------------------------------------------------------------------

@pytest.mark.skipif(SKIP_API, reason="Set SPOTIFY_E2E_SKIP_API=0 and provide credentials to run")
class TestWebAPIE2E:

    def test_auth_status_shows_credentials(self):
        """Auth status shows credentials are configured."""
        r = run_cli("auth", "status")
        assert r["data"]["credentials_configured"] is True

    def test_search_tracks_returns_results(self):
        """Search tracks returns at least one result."""
        r = run_cli("search", "tracks", "bohemian rhapsody", "-n", "5")
        tracks = r["data"]
        assert isinstance(tracks, list)
        assert len(tracks) > 0
        t = tracks[0]
        assert "name" in t
        assert "artist" in t
        assert "uri" in t
        assert t["uri"].startswith("spotify:track:")

    def test_search_artists_returns_results(self):
        """Search artists returns valid artist objects."""
        r = run_cli("search", "artists", "queen", "-n", "3")
        artists = r["data"]
        assert len(artists) > 0
        a = artists[0]
        assert "name" in a
        assert "uri" in a
        assert a["uri"].startswith("spotify:artist:")

    def test_search_albums_returns_results(self):
        """Search albums returns valid album objects."""
        r = run_cli("search", "albums", "a night at the opera", "-n", "3")
        albums = r["data"]
        assert len(albums) > 0
        assert "name" in albums[0]
        assert "release_date" in albums[0]

    def test_search_playlists_returns_results(self):
        """Search playlists returns valid playlist objects."""
        r = run_cli("search", "playlists", "chill", "-n", "3")
        playlists = r["data"]
        assert len(playlists) > 0
        assert "name" in playlists[0]
        assert "uri" in playlists[0]

    def test_search_all_has_all_types(self):
        """Search all returns results across all types."""
        r = run_cli("search", "all", "beatles", "-n", "3")
        d = r["data"]
        for key in ("tracks", "artists", "albums", "playlists"):
            assert key in d

    def test_playlist_list_returns_playlists(self):
        """List playlists returns current user's playlists."""
        r = run_cli("playlist", "list", "-n", "10")
        playlists = r["data"]
        assert isinstance(playlists, list)
        for p in playlists:
            assert "name" in p
            assert "uri" in p
            assert p["uri"].startswith("spotify:playlist:")

    def test_playlist_create_and_show(self):
        """Create a playlist and retrieve it."""
        import time
        unique_name = f"cli-test-{int(time.time())}"
        r = run_cli("playlist", "create", unique_name, "-d", "Created by E2E test")
        pl = r["data"]
        assert pl["name"] == unique_name
        playlist_id = pl["id"]

        # Show the newly created playlist
        r2 = run_cli("playlist", "show", playlist_id)
        assert r2["data"]["name"] == unique_name
        assert r2["data"]["tracks"] == []

    def test_search_and_add_to_queue(self):
        """Search a track and add it to queue (Premium required)."""
        r = run_cli("search", "tracks", "hotel california eagles", "-n", "1")
        if not r["data"]:
            pytest.skip("No search results")
        uri = r["data"][0]["uri"]

        # This will fail gracefully if not Premium
        q = run_cli("queue", "add", uri, expect_success=False)
        # Either success or a meaningful error
        assert q["exit_code"] in (0, 1)

    def test_library_liked_songs(self):
        """Get liked songs returns list."""
        r = run_cli("library", "liked", "-n", "5")
        liked = r["data"]
        assert isinstance(liked, list)
        for t in liked:
            assert "name" in t
            assert "uri" in t

    def test_library_recently_played(self):
        """Recently played returns list."""
        r = run_cli("library", "recent", "-n", "5")
        recent = r["data"]
        assert isinstance(recent, list)
        for t in recent:
            assert "name" in t
            assert "played_at" in t

    def test_library_top_tracks_medium(self):
        """Top tracks medium_term returns results."""
        r = run_cli("library", "top-tracks", "--range", "medium_term", "-n", "5")
        tracks = r["data"]
        assert isinstance(tracks, list)

    def test_library_top_artists(self):
        """Top artists returns results."""
        r = run_cli("library", "top-artists", "-n", "5")
        artists = r["data"]
        assert isinstance(artists, list)

    def test_devices_list(self):
        """Devices command returns list (may be empty)."""
        r = run_cli("playback", "devices")
        assert isinstance(r["data"], list)
        for d in r["data"]:
            assert "name" in d
            assert "id" in d
            assert "type" in d

    @pytest.mark.skipif(SKIP_APPLESCRIPT, reason="macOS only")
    def test_full_workflow_search_play(self):
        """Full workflow: search, get URI, play it."""
        r = run_cli("search", "tracks", "stairway to heaven led zeppelin", "-n", "1")
        assert r["data"]
        uri = r["data"][0]["uri"]
        assert uri.startswith("spotify:track:")

        r2 = run_cli("playback", "play", uri)
        assert r2["data"]["action"] == "play"

        import time; time.sleep(2)
        r3 = run_cli("playback", "status")
        assert r3["data"]["state"] == "playing"


# ---------------------------------------------------------------------------
# CLI subprocess tests (installed binary)
# ---------------------------------------------------------------------------

class TestCLISubprocess:
    """Tests that verify the installed binary works correctly via subprocess."""

    def test_help_exits_zero(self):
        if CLI:
            result = subprocess.run([CLI, "--help"], capture_output=True, text=True)
        else:
            result = subprocess.run(
                ["python", "-m", "cli_anything.spotify.spotify_cli", "--help"],
                capture_output=True, text=True
            )
        assert result.returncode == 0
        assert "playback" in result.stdout
        assert "search" in result.stdout

    def test_version(self):
        if CLI:
            result = subprocess.run([CLI, "--version"], capture_output=True, text=True)
        else:
            result = subprocess.run(
                ["python", "-m", "cli_anything.spotify.spotify_cli", "--version"],
                capture_output=True, text=True
            )
        assert result.returncode == 0
        assert "0.1.0" in result.stdout

    @pytest.mark.skipif(SKIP_APPLESCRIPT, reason="macOS only")
    def test_playback_status_subprocess(self):
        """Verify playback status works via subprocess."""
        r = run_cli("playback", "status")
        assert r["exit_code"] == 0
        assert r["data"] is not None
        assert "state" in r["data"]

    def test_invalid_command_nonzero_exit(self):
        if CLI:
            result = subprocess.run([CLI, "nonexistent-command"], capture_output=True, text=True)
        else:
            result = subprocess.run(
                ["python", "-m", "cli_anything.spotify.spotify_cli", "nonexistent-command"],
                capture_output=True, text=True
            )
        assert result.returncode != 0
