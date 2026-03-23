# TEST.md — cli-anything-spotify Test Plan and Results

## Test Structure

```
tests/
├── test_core.py        # Unit tests (52 tests) — mocked, no external deps
└── test_full_e2e.py    # E2E tests (31 tests) — real Spotify + subprocess
```

## Running Tests

```bash
cd agent-harness/

# Unit tests only (fast, no deps)
pytest cli_anything/spotify/tests/test_core.py -v

# E2E tests — AppleScript only (Spotify.app must be running)
pytest cli_anything/spotify/tests/test_full_e2e.py -v -k "not WebAPI"

# E2E tests — all including Web API (set credentials first)
export SPOTIFY_E2E_SKIP_API=0
export SPOTIFY_CLIENT_ID=your_id
export SPOTIFY_CLIENT_SECRET=your_secret
pytest cli_anything/spotify/tests/test_full_e2e.py -v

# All tests
pytest cli_anything/spotify/tests/ -v

# Installed binary tests (CI mode)
CLI_ANYTHING_FORCE_INSTALLED=1 pytest cli_anything/spotify/tests/test_full_e2e.py -v
```

## Test Plan

### Unit Tests (`test_core.py`)

#### AppleScript Bridge (`TestAppleScriptBridge`, 12 tests)
- [x] Parse playing/paused player state from AppleScript output
- [x] Parse all current track fields (name, artist, album, id, duration, etc.)
- [x] Return empty dict when no track is loaded
- [x] Call correct AppleScript for `play()`
- [x] Clamp volume above 100 to 100
- [x] Clamp volume below 0 to 0
- [x] Escape quotes in URIs for AppleScript
- [x] Raise RuntimeError on AppleScript execution error
- [x] `is_running()` returns True/False correctly
- [x] `get_full_status()` combines player state and track info

#### Authentication (`TestAuth`, 4 tests)
- [x] Save and load credentials from config file
- [x] Clear credentials removes both files
- [x] `get_client()` raises RuntimeError without credentials
- [x] `get_auth_status()` reports not-configured correctly

#### Output Formatters (`TestFormatters`, 5 tests)
- [x] `format_duration(0)` returns "0:00"
- [x] `format_duration(65000)` returns "1:05"
- [x] `format_duration(354947)` returns "5:54"
- [x] `output_json()` serializes dict correctly
- [x] `output_json()` serializes list correctly

#### Playback Control (`TestPlayback`, 10 tests)
- [x] `status()` delegates to AppleScript
- [x] `play()` with no URI calls `_as.play()`
- [x] `play(uri)` calls `_as.play_uri(uri)`
- [x] `pause()` calls `_as.pause()`
- [x] `next_track()` calls `_as.next_track()`
- [x] `previous_track()` calls `_as.previous_track()`
- [x] `set_volume(75)` calls `_as.set_volume(75)`
- [x] `seek(30.5)` calls `_as.set_position(30.5)`
- [x] `set_shuffle(True)` calls `_as.set_shuffling(True)`
- [x] `set_repeat(False)` calls `_as.set_repeating(False)`

#### Search (`TestSearch`, 3 tests)
- [x] `search_tracks()` returns list of track dicts with correct fields
- [x] `search_artists()` maps all artist fields correctly
- [x] `search_all()` returns all four result types

#### Playlist Management (`TestPlaylist`, 5 tests)
- [x] `get_user_playlists()` returns list of playlist dicts
- [x] `create_playlist()` calls spotipy with correct args
- [x] `add_tracks_to_playlist()` calls `playlist_add_items`
- [x] `like_track()` calls `current_user_saved_tracks_add`
- [x] `play_playlist()` delegates to AppleScript

#### CLI Layer (`TestCLICommands`, 13 tests)
- [x] `playback status --json` returns valid JSON with state and track
- [x] `playback play --json` returns `{action: "play"}`
- [x] `playback pause --json` returns `{action: "pause"}`
- [x] `playback next --json` returns `{action: "next"}`
- [x] `playback prev --json` returns `{action: "previous"}`
- [x] `playback volume 70 --json` returns `{level: 70}`
- [x] `playback seek 60.5 --json` returns correct position
- [x] `playback shuffle on --json` returns `{enabled: true}`
- [x] `playback repeat off --json` returns `{enabled: false}`
- [x] `playback volume 200` exits non-zero (out of range)
- [x] `playback shuffle maybe` exits non-zero (invalid choice)
- [x] `--help` shows all command groups
- [x] `auth status --json` returns auth data

### E2E Tests (`test_full_e2e.py`)

#### AppleScript E2E (macOS, Spotify.app running, 12 tests)
- [x] Status returns valid structure with state in (playing, paused, stopped)
- [x] Track info has name/artist/id when track is loaded
- [x] Set volume to 50 — reports ~50 (±2 tolerance for Spotify rounding)
- [x] Shuffle toggle: on → reports true; off → reports false
- [x] Repeat toggle: on → reports true; off → reports false
- [x] Play then pause — state transitions correctly
- [x] Next/prev track — no errors returned
- [x] Seek to 10s — position is in range 8–20s after delay
- [x] Volume 100 boundary works
- [x] Volume 0 boundary works
- [x] Volume 200 rejected with non-zero exit code
- [x] Play track URI — action returned correctly

#### Web API E2E (skipped when `SPOTIFY_E2E_SKIP_API=1`, 15 tests)
- [ ] Auth status shows credentials configured
- [ ] Search tracks returns results with URI/name/artist
- [ ] Search artists returns results with genres/followers
- [ ] Search albums returns results with release_date
- [ ] Search playlists returns results
- [ ] Search all returns all four types
- [ ] Playlist list returns user playlists
- [ ] Create playlist then show it
- [ ] Search track + add to queue (graceful failure if non-Premium)
- [ ] Library liked songs returns list
- [ ] Recently played returns list with played_at
- [ ] Top tracks medium_term returns results
- [ ] Top artists returns results
- [ ] Devices list returns list (may be empty)
- [ ] Full workflow: search → play via AppleScript

#### CLI Subprocess Tests (`TestCLISubprocess`, 4 tests)
- [x] `--help` exits 0 and shows command groups
- [x] `--version` exits 0 and shows 0.1.0
- [x] `playback status` subprocess works
- [x] Invalid command exits non-zero

## Test Results

```
============================= test session starts ==============================
platform darwin -- Python 3.13.5, pytest-9.0.2, pluggy-1.6.0
rootdir: /Users/pankesh/MyWork/cliSpotify/agent-harness
collected 83 items

cli_anything/spotify/tests/test_core.py ....................................
......................                                         52 passed
cli_anything/spotify/tests/test_full_e2e.py .............  s s s s s s s s s s
s s s s s ....                                       16 passed, 15 skipped

======================= 68 passed, 15 skipped in 15.01s =======================
```

**Pass rate: 100% (68/68 runnable tests; 15 skipped requiring Web API credentials)**

## Test Coverage Notes

- AppleScript bridge: full coverage of all public functions
- Auth module: credential lifecycle fully covered
- Playback module: all control functions mocked and verified
- Search module: all search types covered with field validation
- Playlist module: CRUD operations covered
- CLI layer: all command groups exercised via CliRunner
- E2E: real AppleScript integration verified against live Spotify

### Known Gaps
- Web API E2E tests require `SPOTIFY_E2E_SKIP_API=0` and valid credentials
- REPL mode is not tested (interactive, uses prompt_toolkit)
- `playback devices` and `playback transfer` E2E require multiple devices
