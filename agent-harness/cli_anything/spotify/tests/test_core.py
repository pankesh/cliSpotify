"""
Unit tests for cli-anything-spotify core modules.

Uses only synthetic data and mocks — no real Spotify or AppleScript required.
Run with: pytest tests/test_core.py -v
"""

import json
import subprocess
from unittest.mock import patch, MagicMock, call
import pytest


# ---------------------------------------------------------------------------
# applescript.py tests
# ---------------------------------------------------------------------------

class TestAppleScriptBridge:

    def _mock_run(self, output: str):
        """Helper: mock subprocess.run to return given output."""
        m = MagicMock()
        m.returncode = 0
        m.stdout = output
        m.stderr = ""
        return m

    @patch("subprocess.run")
    def test_get_player_state_playing(self, mock_run):
        mock_run.return_value = self._mock_run("playing|80|45.5|false|true\n")
        from cli_anything.spotify.core.applescript import get_player_state
        state = get_player_state()
        assert state["state"] == "playing"
        assert state["volume"] == 80
        assert state["position_sec"] == pytest.approx(45.5)
        assert state["shuffling"] is False
        assert state["repeating"] is True

    @patch("subprocess.run")
    def test_get_player_state_paused(self, mock_run):
        mock_run.return_value = self._mock_run("paused|60|0.0|true|false\n")
        from cli_anything.spotify.core.applescript import get_player_state
        state = get_player_state()
        assert state["state"] == "paused"
        assert state["shuffling"] is True
        assert state["repeating"] is False

    @patch("subprocess.run")
    def test_get_current_track(self, mock_run):
        raw = "\x01".join(["Bohemian Rhapsody", "Queen", "A Night at the Opera", "spotify:track:abc123", "354947", "spotify:track:abc123", "https://art.url", "11", "false"]) + "\n"
        mock_run.return_value = self._mock_run(raw)
        from cli_anything.spotify.core.applescript import get_current_track
        track = get_current_track()
        assert track["name"] == "Bohemian Rhapsody"
        assert track["artist"] == "Queen"
        assert track["album"] == "A Night at the Opera"
        assert track["id"] == "spotify:track:abc123"
        assert track["duration_ms"] == 354947
        assert track["track_number"] == 11
        assert track["starred"] is False

    @patch("subprocess.run")
    def test_get_current_track_empty(self, mock_run):
        mock_run.return_value = self._mock_run("")
        from cli_anything.spotify.core.applescript import get_current_track
        track = get_current_track()
        assert track == {}

    @patch("subprocess.run")
    def test_play(self, mock_run):
        mock_run.return_value = self._mock_run("")
        from cli_anything.spotify.core.applescript import play
        play()
        assert mock_run.called
        script_arg = mock_run.call_args[0][0]
        assert "play" in " ".join(script_arg)

    @patch("subprocess.run")
    def test_set_volume_clamps(self, mock_run):
        mock_run.return_value = self._mock_run("")
        from cli_anything.spotify.core.applescript import set_volume
        set_volume(150)  # over max
        script_arg = mock_run.call_args[0][0]
        assert "100" in " ".join(script_arg)

    @patch("subprocess.run")
    def test_set_volume_clamps_low(self, mock_run):
        mock_run.return_value = self._mock_run("")
        from cli_anything.spotify.core.applescript import set_volume
        set_volume(-10)  # below min
        script_arg = mock_run.call_args[0][0]
        assert "0" in " ".join(script_arg)

    @patch("subprocess.run")
    def test_play_uri_passes_uri_as_argv(self, mock_run):
        mock_run.return_value = self._mock_run("")
        from cli_anything.spotify.core.applescript import play_uri
        uri = 'spotify:track:abc"def'  # URI with quote — must not be injected into script source
        play_uri(uri)
        call_args = mock_run.call_args[0][0]
        # URI is passed as a separate argv argument after "--", not interpolated into the script
        assert uri in call_args
        assert "--" in call_args

    @patch("subprocess.run")
    def test_applescript_error_raises(self, mock_run):
        m = MagicMock()
        m.returncode = 1
        m.stderr = "execution error"
        m.stdout = ""
        mock_run.return_value = m
        from cli_anything.spotify.core.applescript import play
        with pytest.raises(RuntimeError, match="AppleScript error"):
            play()

    @patch("subprocess.run")
    def test_is_running_true(self, mock_run):
        mock_run.return_value = self._mock_run("true\n")
        from cli_anything.spotify.core.applescript import is_running
        assert is_running() is True

    @patch("subprocess.run")
    def test_is_running_false(self, mock_run):
        mock_run.return_value = self._mock_run("false\n")
        from cli_anything.spotify.core.applescript import is_running
        assert is_running() is False

    @patch("subprocess.run")
    def test_get_full_status_combines(self, mock_run):
        responses = [
            "playing|75|30.0|false|false\n",
            "\x01".join(["My Song", "Artist", "Album", "spotify:track:xyz", "200000", "spotify:track:xyz", "https://art", "1", "false"]) + "\n",
        ]
        mock_run.side_effect = [
            type("R", (), {"returncode": 0, "stdout": r, "stderr": ""})()
            for r in responses
        ]
        from cli_anything.spotify.core.applescript import get_full_status
        status = get_full_status()
        assert status["state"] == "playing"
        assert status["track"]["name"] == "My Song"


# ---------------------------------------------------------------------------
# auth.py tests
# ---------------------------------------------------------------------------

class TestAuth:

    def test_save_and_load_credentials(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "cli_anything.spotify.core.auth.CONFIG_DIR", tmp_path
        )
        monkeypatch.setattr(
            "cli_anything.spotify.core.auth.CREDS_FILE", tmp_path / "credentials.json"
        )
        from cli_anything.spotify.core.auth import save_credentials, _load_credentials
        save_credentials("test_id", "test_secret")
        creds = _load_credentials()
        assert creds["client_id"] == "test_id"
        assert creds["client_secret"] == "test_secret"
        assert creds["redirect_uri"] == "http://localhost:8888/callback"

    def test_clear_credentials(self, tmp_path, monkeypatch):
        creds_file = tmp_path / "credentials.json"
        cache_file = tmp_path / ".spotify_token_cache"
        creds_file.write_text('{"client_id": "x"}')
        cache_file.write_text("{}")
        monkeypatch.setattr("cli_anything.spotify.core.auth.CREDS_FILE", creds_file)
        monkeypatch.setattr("cli_anything.spotify.core.auth.CACHE_FILE", cache_file)
        from cli_anything.spotify.core.auth import clear_credentials
        clear_credentials()
        assert not creds_file.exists()
        assert not cache_file.exists()

    def test_get_client_raises_without_creds(self, tmp_path, monkeypatch):
        monkeypatch.setattr("cli_anything.spotify.core.auth.CREDS_FILE", tmp_path / "missing.json")
        monkeypatch.delenv("SPOTIFY_CLIENT_ID", raising=False)
        monkeypatch.delenv("SPOTIFY_CLIENT_SECRET", raising=False)
        from cli_anything.spotify.core.auth import get_client
        with pytest.raises(RuntimeError, match="credentials not configured"):
            get_client()

    def test_get_auth_status_not_configured(self, tmp_path, monkeypatch):
        monkeypatch.setattr("cli_anything.spotify.core.auth.CREDS_FILE", tmp_path / "missing.json")
        monkeypatch.setattr("cli_anything.spotify.core.auth.CACHE_FILE", tmp_path / "missing_cache")
        monkeypatch.delenv("SPOTIFY_CLIENT_ID", raising=False)
        monkeypatch.delenv("SPOTIFY_CLIENT_SECRET", raising=False)
        from cli_anything.spotify.core.auth import get_auth_status
        status = get_auth_status()
        assert status["credentials_configured"] is False
        assert status["token_cached"] is False

    def test_load_credentials_malformed_json(self, tmp_path, monkeypatch):
        creds_file = tmp_path / "credentials.json"
        creds_file.write_text("{ not valid json }")
        monkeypatch.setattr("cli_anything.spotify.core.auth.CREDS_FILE", creds_file)
        from cli_anything.spotify.core.auth import _load_credentials
        with pytest.raises(RuntimeError, match="unreadable"):
            _load_credentials()

    def test_complete_auth_flow_error_url(self, tmp_path, monkeypatch):
        creds_file = tmp_path / "credentials.json"
        import json as _json
        creds_file.write_text(_json.dumps({"client_id": "x", "client_secret": "y", "redirect_uri": "http://localhost:8888/callback"}))
        monkeypatch.setattr("cli_anything.spotify.core.auth.CREDS_FILE", creds_file)
        monkeypatch.setattr("cli_anything.spotify.core.auth.CACHE_FILE", tmp_path / "cache")
        from cli_anything.spotify.core.auth import complete_auth_flow
        with pytest.raises(RuntimeError, match="authorization denied"):
            complete_auth_flow("http://localhost:8888/callback?error=access_denied")

    @patch("cli_anything.spotify.core.auth.get_client")
    def test_get_auth_status_token_error(self, mock_get_client, tmp_path, monkeypatch):
        creds_file = tmp_path / "credentials.json"
        cache_file = tmp_path / "cache"
        import json as _json
        creds_file.write_text(_json.dumps({"client_id": "x", "client_secret": "y", "redirect_uri": "http://localhost:8888/callback"}))
        cache_file.write_text("{}")
        monkeypatch.setattr("cli_anything.spotify.core.auth.CREDS_FILE", creds_file)
        monkeypatch.setattr("cli_anything.spotify.core.auth.CACHE_FILE", cache_file)
        monkeypatch.delenv("SPOTIFY_CLIENT_ID", raising=False)
        monkeypatch.delenv("SPOTIFY_CLIENT_SECRET", raising=False)
        mock_get_client.side_effect = Exception("Token expired")
        from cli_anything.spotify.core.auth import get_auth_status
        status = get_auth_status()
        assert status["credentials_configured"] is True
        assert status["token_cached"] is True
        assert "token_error" in status
        assert "Token expired" in status["token_error"]


# ---------------------------------------------------------------------------
# formatters.py tests
# ---------------------------------------------------------------------------

class TestFormatters:

    def test_format_duration_zero(self):
        from cli_anything.spotify.utils.formatters import format_duration
        assert format_duration(0) == "0:00"

    def test_format_duration_seconds(self):
        from cli_anything.spotify.utils.formatters import format_duration
        assert format_duration(65000) == "1:05"

    def test_format_duration_minutes(self):
        from cli_anything.spotify.utils.formatters import format_duration
        assert format_duration(354947) == "5:54"

    def test_output_json_serializes(self, capsys):
        from cli_anything.spotify.utils.formatters import output_json
        output_json({"key": "value", "num": 42})
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["key"] == "value"
        assert data["num"] == 42

    def test_output_json_list(self, capsys):
        from cli_anything.spotify.utils.formatters import output_json
        output_json([1, 2, 3])
        captured = capsys.readouterr()
        assert json.loads(captured.out) == [1, 2, 3]


# ---------------------------------------------------------------------------
# playback.py tests
# ---------------------------------------------------------------------------

class TestPlayback:

    @patch("cli_anything.spotify.core.applescript.get_full_status")
    def test_status_delegates_to_applescript(self, mock_status):
        mock_status.return_value = {"state": "playing", "track": {}}
        from cli_anything.spotify.core.playback import status
        result = status()
        assert result["state"] == "playing"
        mock_status.assert_called_once()

    @patch("cli_anything.spotify.core.applescript.play")
    def test_play_no_uri(self, mock_play):
        from cli_anything.spotify.core.playback import play
        result = play()
        mock_play.assert_called_once()
        assert result["action"] == "play"
        assert result["uri"] is None

    @patch("cli_anything.spotify.core.applescript.play_uri")
    def test_play_with_uri(self, mock_play_uri):
        from cli_anything.spotify.core.playback import play
        result = play("spotify:track:abc")
        mock_play_uri.assert_called_once_with("spotify:track:abc")
        assert result["uri"] == "spotify:track:abc"

    @patch("cli_anything.spotify.core.applescript.pause")
    def test_pause(self, mock_pause):
        from cli_anything.spotify.core.playback import pause
        result = pause()
        mock_pause.assert_called_once()
        assert result["action"] == "pause"

    @patch("cli_anything.spotify.core.applescript.next_track")
    def test_next_track(self, mock_next):
        from cli_anything.spotify.core.playback import next_track
        result = next_track()
        mock_next.assert_called_once()
        assert result["action"] == "next"

    @patch("cli_anything.spotify.core.applescript.previous_track")
    def test_previous_track(self, mock_prev):
        from cli_anything.spotify.core.playback import previous_track
        result = previous_track()
        mock_prev.assert_called_once()
        assert result["action"] == "previous"

    @patch("cli_anything.spotify.core.applescript.set_volume")
    def test_set_volume(self, mock_vol):
        from cli_anything.spotify.core.playback import set_volume
        result = set_volume(75)
        mock_vol.assert_called_once_with(75)
        assert result["level"] == 75

    @patch("cli_anything.spotify.core.applescript.set_position")
    def test_seek(self, mock_seek):
        from cli_anything.spotify.core.playback import seek
        result = seek(30.5)
        mock_seek.assert_called_once_with(30.5)
        assert result["position_sec"] == pytest.approx(30.5)

    @patch("cli_anything.spotify.core.applescript.set_shuffling")
    def test_shuffle_on(self, mock_shuf):
        from cli_anything.spotify.core.playback import set_shuffle
        result = set_shuffle(True)
        mock_shuf.assert_called_once_with(True)
        assert result["enabled"] is True

    @patch("cli_anything.spotify.core.applescript.set_repeating")
    def test_repeat_off(self, mock_rep):
        from cli_anything.spotify.core.playback import set_repeat
        result = set_repeat(False)
        mock_rep.assert_called_once_with(False)
        assert result["enabled"] is False

    @patch("cli_anything.spotify.core.playback.get_client")
    def test_add_to_queue_active_device(self, mock_get_client):
        sp = MagicMock()
        sp.devices.return_value = {"devices": [
            {"id": "dev1", "is_active": False},
            {"id": "dev2", "is_active": True},
        ]}
        mock_get_client.return_value = sp
        from cli_anything.spotify.core.playback import add_to_queue
        result = add_to_queue("spotify:track:abc")
        sp.add_to_queue.assert_called_once_with("spotify:track:abc", device_id="dev2")
        assert "note" not in result

    @patch("cli_anything.spotify.core.playback.get_client")
    def test_add_to_queue_fallback_device(self, mock_get_client):
        sp = MagicMock()
        sp.devices.return_value = {"devices": [
            {"id": "dev1", "is_active": False},
        ]}
        mock_get_client.return_value = sp
        from cli_anything.spotify.core.playback import add_to_queue
        result = add_to_queue("spotify:track:abc")
        sp.add_to_queue.assert_called_once_with("spotify:track:abc", device_id="dev1")
        assert "note" in result
        assert result["device_id"] == "dev1"

    @patch("cli_anything.spotify.core.playback.get_client")
    def test_add_to_queue_no_devices(self, mock_get_client):
        sp = MagicMock()
        sp.devices.return_value = {"devices": []}
        mock_get_client.return_value = sp
        from cli_anything.spotify.core.playback import add_to_queue
        result = add_to_queue("spotify:track:abc")
        sp.add_to_queue.assert_called_once_with("spotify:track:abc", device_id=None)
        assert "note" not in result


# ---------------------------------------------------------------------------
# search.py tests
# ---------------------------------------------------------------------------

class TestSearch:

    def _make_track(self, name="Track", artist="Artist", album="Album"):
        return {
            "id": "abc123",
            "uri": f"spotify:track:abc123",
            "name": name,
            "artists": [{"name": artist}],
            "album": {"name": album},
            "duration_ms": 200000,
            "popularity": 70,
            "explicit": False,
        }

    def _make_artist(self, name="Artist"):
        return {
            "id": "art123",
            "uri": "spotify:artist:art123",
            "name": name,
            "genres": ["rock", "pop"],
            "popularity": 80,
            "followers": {"total": 1000000},
        }

    @patch("cli_anything.spotify.core.search.get_client")
    def test_search_tracks_returns_list(self, mock_get_client):
        sp = MagicMock()
        sp.search.return_value = {"tracks": {"items": [self._make_track("Song 1"), self._make_track("Song 2")]}}
        mock_get_client.return_value = sp
        from cli_anything.spotify.core.search import search_tracks
        results = search_tracks("test", limit=2)
        assert len(results) == 2
        assert results[0]["name"] == "Song 1"
        assert "uri" in results[0]
        assert "duration_ms" in results[0]

    @patch("cli_anything.spotify.core.search.get_client")
    def test_search_artists_maps_fields(self, mock_get_client):
        sp = MagicMock()
        sp.search.return_value = {"artists": {"items": [self._make_artist("Queen")]}}
        mock_get_client.return_value = sp
        from cli_anything.spotify.core.search import search_artists
        results = search_artists("queen")
        assert results[0]["name"] == "Queen"
        assert "genres" in results[0]
        assert "followers" in results[0]

    @patch("cli_anything.spotify.core.search.get_client")
    def test_search_all_returns_all_types(self, mock_get_client):
        sp = MagicMock()
        sp.search.return_value = {
            "tracks": {"items": [self._make_track()]},
            "artists": {"items": [self._make_artist()]},
            "albums": {"items": []},
            "playlists": {"items": []},
        }
        mock_get_client.return_value = sp
        from cli_anything.spotify.core.search import search_all
        results = search_all("test")
        assert "tracks" in results
        assert "artists" in results
        assert "albums" in results
        assert "playlists" in results
        assert len(results["tracks"]) == 1

    @patch("cli_anything.spotify.core.search.get_client")
    def test_get_recommendations_no_seeds_raises(self, mock_get_client):
        from cli_anything.spotify.core.search import get_recommendations
        with pytest.raises(ValueError, match="seed"):
            get_recommendations()

    @patch("cli_anything.spotify.core.search.get_client")
    def test_search_tracks_missing_api_key(self, mock_get_client):
        sp = MagicMock()
        sp.search.return_value = {}  # missing "tracks" key
        mock_get_client.return_value = sp
        from cli_anything.spotify.core.search import search_tracks
        results = search_tracks("test")
        assert results == []


# ---------------------------------------------------------------------------
# playlist.py tests
# ---------------------------------------------------------------------------

class TestPlaylist:

    def _make_playlist(self, name="Playlist 1"):
        return {
            "id": "pl123",
            "uri": "spotify:playlist:pl123",
            "name": name,
            "owner": {"display_name": "TestUser"},
            "tracks": {"total": 10},
            "public": False,
            "collaborative": False,
            "description": "",
        }

    @patch("cli_anything.spotify.core.playlist.get_client")
    def test_get_user_playlists(self, mock_get_client):
        sp = MagicMock()
        sp.current_user_playlists.return_value = {
            "items": [self._make_playlist("My Playlist"), self._make_playlist("Workout")]
        }
        mock_get_client.return_value = sp
        from cli_anything.spotify.core.playlist import get_user_playlists
        results = get_user_playlists()
        assert len(results) == 2
        assert results[0]["name"] == "My Playlist"

    @patch("cli_anything.spotify.core.playlist.get_client")
    def test_create_playlist(self, mock_get_client):
        sp = MagicMock()
        sp.current_user.return_value = {"id": "user123"}
        sp.user_playlist_create.return_value = self._make_playlist("New Playlist")
        mock_get_client.return_value = sp
        from cli_anything.spotify.core.playlist import create_playlist
        result = create_playlist("New Playlist", description="test", public=False)
        assert result["name"] == "New Playlist"
        sp.user_playlist_create.assert_called_once_with(
            "user123", "New Playlist", public=False, description="test"
        )

    @patch("cli_anything.spotify.core.playlist.get_client")
    def test_add_tracks(self, mock_get_client):
        sp = MagicMock()
        mock_get_client.return_value = sp
        from cli_anything.spotify.core.playlist import add_tracks_to_playlist
        result = add_tracks_to_playlist("pl123", ["spotify:track:1", "spotify:track:2"])
        sp.playlist_add_items.assert_called_once_with("pl123", ["spotify:track:1", "spotify:track:2"])
        assert result["count"] == 2

    @patch("cli_anything.spotify.core.playlist.get_client")
    def test_like_track(self, mock_get_client):
        sp = MagicMock()
        mock_get_client.return_value = sp
        from cli_anything.spotify.core.playlist import like_track
        result = like_track("track123")
        sp.current_user_saved_tracks_add.assert_called_once_with(["track123"])
        assert result["action"] == "like"

    @patch("cli_anything.spotify.core.applescript.play_uri")
    def test_play_playlist(self, mock_play_uri):
        from cli_anything.spotify.core.playlist import play_playlist
        result = play_playlist("spotify:playlist:abc")
        mock_play_uri.assert_called_once_with("spotify:playlist:abc")
        assert result["action"] == "play_playlist"

    def test_track_dict_null_track(self):
        from cli_anything.spotify.core.playlist import _track_dict
        assert _track_dict({"track": None, "added_at": "2024-01-01"}) == {}
        assert _track_dict({"track": {"id": None}, "added_at": "2024-01-01"}) == {}
        assert _track_dict({"added_at": "2024-01-01"}) == {}

    @patch("cli_anything.spotify.core.playlist.get_client")
    def test_get_playlist_reuses_first_page(self, mock_get_client):
        sp = MagicMock()
        track_item = {
            "track": {"id": "t1", "uri": "spotify:track:t1", "name": "Song", "artists": [{"name": "Artist"}], "album": {"name": "Album"}, "duration_ms": 200000},
            "added_at": "2024-01-01",
        }
        sp.playlist.return_value = {
            "id": "pl1", "uri": "spotify:playlist:pl1", "name": "My Playlist",
            "owner": {"display_name": "User"}, "tracks": {"total": 1, "items": [track_item], "next": None},
            "public": False, "collaborative": False, "description": "",
        }
        mock_get_client.return_value = sp
        from cli_anything.spotify.core.playlist import get_playlist
        result = get_playlist("pl1", tracks_limit=50)
        sp.playlist_items.assert_not_called()
        assert len(result["tracks"]) == 1
        assert result["tracks"][0]["name"] == "Song"

    @patch("cli_anything.spotify.core.playlist.get_client")
    def test_get_playlist_fetches_next_page(self, mock_get_client):
        sp = MagicMock()
        track_item = {
            "track": {"id": "t1", "uri": "spotify:track:t1", "name": "Song", "artists": [{"name": "Artist"}], "album": {"name": "Album"}, "duration_ms": 200000},
            "added_at": "2024-01-01",
        }
        sp.playlist.return_value = {
            "id": "pl1", "uri": "spotify:playlist:pl1", "name": "My Playlist",
            "owner": {"display_name": "User"}, "tracks": {"total": 200, "items": [track_item], "next": "https://api.spotify.com/next"},
            "public": False, "collaborative": False, "description": "",
        }
        sp.playlist_items.return_value = {"items": [track_item, track_item]}
        mock_get_client.return_value = sp
        from cli_anything.spotify.core.playlist import get_playlist
        result = get_playlist("pl1", tracks_limit=100)
        sp.playlist_items.assert_called_once()
        assert len(result["tracks"]) == 2


# ---------------------------------------------------------------------------
# CLI (Click) tests
# ---------------------------------------------------------------------------

class TestCLICommands:
    """Test the Click CLI layer via CliRunner."""

    def setup_method(self):
        from click.testing import CliRunner
        self.runner = CliRunner()
        from cli_anything.spotify.spotify_cli import cli
        self.cli = cli

    @patch("cli_anything.spotify.core.applescript.get_full_status")
    def test_playback_status_json(self, mock_status):
        mock_status.return_value = {
            "state": "playing",
            "volume": 80,
            "position_sec": 30.0,
            "shuffling": False,
            "repeating": True,
            "track": {"name": "Test Song", "artist": "Test Artist"},
        }
        result = self.runner.invoke(self.cli, ["--json", "playback", "status"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["state"] == "playing"
        assert data["track"]["name"] == "Test Song"

    @patch("cli_anything.spotify.core.applescript.play")
    def test_playback_play_no_uri(self, mock_play):
        result = self.runner.invoke(self.cli, ["--json", "playback", "play"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["action"] == "play"

    @patch("cli_anything.spotify.core.applescript.pause")
    def test_playback_pause(self, mock_pause):
        result = self.runner.invoke(self.cli, ["--json", "playback", "pause"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["action"] == "pause"

    @patch("cli_anything.spotify.core.applescript.next_track")
    def test_playback_next(self, mock_next):
        result = self.runner.invoke(self.cli, ["--json", "playback", "next"])
        assert result.exit_code == 0
        assert json.loads(result.output)["action"] == "next"

    @patch("cli_anything.spotify.core.applescript.previous_track")
    def test_playback_prev(self, mock_prev):
        result = self.runner.invoke(self.cli, ["--json", "playback", "prev"])
        assert result.exit_code == 0
        assert json.loads(result.output)["action"] == "previous"

    @patch("cli_anything.spotify.core.applescript.set_volume")
    def test_playback_volume(self, mock_vol):
        result = self.runner.invoke(self.cli, ["--json", "playback", "volume", "70"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["level"] == 70

    @patch("cli_anything.spotify.core.applescript.set_position")
    def test_playback_seek(self, mock_seek):
        result = self.runner.invoke(self.cli, ["--json", "playback", "seek", "60.5"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["position_sec"] == pytest.approx(60.5)

    @patch("cli_anything.spotify.core.applescript.set_shuffling")
    def test_playback_shuffle_on(self, mock_shuf):
        result = self.runner.invoke(self.cli, ["--json", "playback", "shuffle", "on"])
        assert result.exit_code == 0
        assert json.loads(result.output)["enabled"] is True

    @patch("cli_anything.spotify.core.applescript.set_repeating")
    def test_playback_repeat_off(self, mock_rep):
        result = self.runner.invoke(self.cli, ["--json", "playback", "repeat", "off"])
        assert result.exit_code == 0
        assert json.loads(result.output)["enabled"] is False

    def test_volume_out_of_range(self):
        result = self.runner.invoke(self.cli, ["playback", "volume", "150"])
        assert result.exit_code != 0

    def test_shuffle_invalid_state(self):
        result = self.runner.invoke(self.cli, ["playback", "shuffle", "maybe"])
        assert result.exit_code != 0

    def test_help_shows_groups(self):
        result = self.runner.invoke(self.cli, ["--help"])
        assert result.exit_code == 0
        for group in ["playback", "search", "playlist", "library", "auth", "queue", "repl"]:
            assert group in result.output

    @patch("cli_anything.spotify.core.auth.get_auth_status")
    def test_auth_status_json(self, mock_auth_status):
        mock_auth_status.return_value = {
            "credentials_configured": True,
            "token_cached": True,
            "client_id": "abc12345...",
            "redirect_uri": "http://localhost:8888/callback",
            "user": {"display_name": "Test User", "email": "test@example.com", "product": "premium"},
        }
        result = self.runner.invoke(self.cli, ["--json", "auth", "status"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["credentials_configured"] is True
        assert data["user"]["display_name"] == "Test User"

    @patch("cli_anything.spotify.core.search.get_client")
    def test_search_tracks_cli(self, mock_get_client):
        sp = MagicMock()
        sp.search.return_value = {"tracks": {"items": [{
            "id": "t1", "uri": "spotify:track:t1", "name": "Test Track",
            "artists": [{"name": "Test Artist"}], "album": {"name": "Test Album"},
            "duration_ms": 200000, "popularity": 70, "explicit": False,
        }]}}
        mock_get_client.return_value = sp
        result = self.runner.invoke(self.cli, ["--json", "search", "tracks", "test"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert len(data) == 1
        assert data[0]["name"] == "Test Track"

    @patch("cli_anything.spotify.core.search.get_client")
    def test_search_artists_cli(self, mock_get_client):
        sp = MagicMock()
        sp.search.return_value = {"artists": {"items": [{
            "id": "a1", "uri": "spotify:artist:a1", "name": "Test Artist",
            "genres": ["rock"], "popularity": 80, "followers": {"total": 5000},
        }]}}
        mock_get_client.return_value = sp
        result = self.runner.invoke(self.cli, ["--json", "search", "artists", "test"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data[0]["name"] == "Test Artist"

    @patch("cli_anything.spotify.core.search.get_client")
    def test_search_all_cli(self, mock_get_client):
        sp = MagicMock()
        sp.search.return_value = {"tracks": {"items": []}, "artists": {"items": []}, "albums": {"items": []}, "playlists": {"items": []}}
        mock_get_client.return_value = sp
        result = self.runner.invoke(self.cli, ["--json", "search", "all", "test"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "tracks" in data and "artists" in data and "albums" in data and "playlists" in data

    @patch("cli_anything.spotify.core.playlist.get_client")
    def test_playlist_list_cli(self, mock_get_client):
        sp = MagicMock()
        sp.current_user_playlists.return_value = {"items": [{
            "id": "pl1", "uri": "spotify:playlist:pl1", "name": "My Playlist",
            "owner": {"display_name": "User"}, "tracks": {"total": 5},
            "public": False, "collaborative": False, "description": "",
        }]}
        mock_get_client.return_value = sp
        result = self.runner.invoke(self.cli, ["--json", "playlist", "list"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data[0]["name"] == "My Playlist"

    @patch("cli_anything.spotify.core.playlist.get_client")
    def test_library_liked_cli(self, mock_get_client):
        sp = MagicMock()
        sp.current_user_saved_tracks.return_value = {"items": [{
            "track": {"id": "t1", "uri": "spotify:track:t1", "name": "Liked Song",
                      "artists": [{"name": "Artist"}], "album": {"name": "Album"}, "duration_ms": 180000},
            "added_at": "2024-01-01",
        }]}
        mock_get_client.return_value = sp
        result = self.runner.invoke(self.cli, ["--json", "library", "liked"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data[0]["name"] == "Liked Song"

    @patch("cli_anything.spotify.core.playlist.get_client")
    def test_library_recent_cli(self, mock_get_client):
        sp = MagicMock()
        sp.current_user_recently_played.return_value = {"items": [{
            "track": {"id": "t1", "uri": "spotify:track:t1", "name": "Recent Song",
                      "artists": [{"name": "Artist"}], "album": {"name": "Album"}},
            "played_at": "2024-01-01T12:00:00Z",
        }]}
        mock_get_client.return_value = sp
        result = self.runner.invoke(self.cli, ["--json", "library", "recent"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data[0]["name"] == "Recent Song"
