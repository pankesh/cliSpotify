---
name: cli-anything-spotify
version: 0.1.0
description: CLI harness for Spotify on macOS — playback control (via AppleScript, no auth), search, playlists, library (via Spotify Web API, requires auth)
install: pip install -e /path/to/agent-harness
binary: cli-anything-spotify
requires_auth: partial
platforms: [macos]
tags: [spotify, music, playback, search, playlist]
---

# cli-anything-spotify Skill

Controls Spotify on macOS. Two modes:
1. **No auth** — playback control via AppleScript (Spotify.app must be running)
2. **With auth** — search, playlists, library, queue via Spotify Web API

## Setup

### Auth (for search/playlists/library)
```bash
cli-anything-spotify auth login   # prompts for Client ID and Client Secret
cli-anything-spotify auth status  # verify
```

Create Spotify app at https://developer.spotify.com/dashboard.
Add `http://localhost:8888/callback` as Redirect URI.

### Environment variables (alternative to login)
```bash
export SPOTIFY_CLIENT_ID=your_id
export SPOTIFY_CLIENT_SECRET=your_secret
```

## Command Reference

### Playback (no auth needed)

| Command | Description |
|---------|-------------|
| `playback status` | Show current track + player state |
| `playback play [URI]` | Resume or play specific URI |
| `playback pause` | Pause |
| `playback toggle` | Toggle play/pause |
| `playback next` | Skip to next track |
| `playback prev` | Go to previous track |
| `playback volume LEVEL` | Set volume 0–100 |
| `playback seek SECONDS` | Seek to position |
| `playback shuffle on\|off` | Enable/disable shuffle |
| `playback repeat on\|off` | Enable/disable repeat |
| `playback devices` | List Spotify Connect devices (auth) |
| `playback transfer DEVICE_ID` | Transfer playback to device (auth) |

### Queue (auth + Premium required)

| Command | Description |
|---------|-------------|
| `queue add URI` | Add track URI to queue |

### Search (auth required)

| Command | Description |
|---------|-------------|
| `search tracks QUERY [-n N]` | Search tracks |
| `search artists QUERY [-n N]` | Search artists |
| `search albums QUERY [-n N]` | Search albums |
| `search playlists QUERY [-n N]` | Search playlists |
| `search all QUERY [-n N]` | Search all types |
| `search recommend [--track ID] [--artist ID] [--genre NAME]` | Get recommendations |

### Playlists (auth required)

| Command | Description |
|---------|-------------|
| `playlist list [-n N]` | List your playlists |
| `playlist show PLAYLIST_ID` | Show playlist + tracks |
| `playlist create NAME [-d DESC] [--public]` | Create playlist |
| `playlist add PLAYLIST_ID URI...` | Add tracks |
| `playlist remove PLAYLIST_ID URI...` | Remove tracks |
| `playlist play URI` | Play playlist via local app |

### Library (auth required)

| Command | Description |
|---------|-------------|
| `library liked [-n N]` | Show liked songs |
| `library like TRACK_ID` | Like a track |
| `library unlike TRACK_ID` | Unlike a track |
| `library recent [-n N]` | Recently played |
| `library top-tracks [--range short_term\|medium_term\|long_term]` | Top tracks |
| `library top-artists [--range ...]` | Top artists |

### Auth

| Command | Description |
|---------|-------------|
| `auth login` | Authenticate with Spotify OAuth2 |
| `auth logout` | Clear credentials and token |
| `auth status` | Show auth state and user info |

### REPL

```bash
cli-anything-spotify repl
```
Interactive mode with Tab completion and history.

## JSON Output Mode

Prefix any command with `--json` for machine-readable output:

```bash
cli-anything-spotify --json playback status
cli-anything-spotify --json search tracks "radiohead" -n 5
cli-anything-spotify --json playlist list
```

## Agent Usage Patterns

### Get current track URI (for queuing/playing)
```bash
cli-anything-spotify --json playback status | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['track']['id'])"
```

### Search and immediately play
```bash
URI=$(cli-anything-spotify --json search tracks "yesterday beatles" -n 1 | python3 -c "import sys,json; print(json.load(sys.stdin)[0]['uri'])")
cli-anything-spotify playback play "$URI"
```

### Add current track to a playlist
```bash
TRACK_URI=$(cli-anything-spotify --json playback status | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['track']['spotify_url'])")
cli-anything-spotify playlist add <playlist_id> "$TRACK_URI"
```

### Volume fade (example loop)
```bash
for v in 80 60 40 20 0; do cli-anything-spotify playback volume $v; sleep 1; done
```

## JSON Schema Examples

### `playback status` output
```json
{
  "state": "playing",
  "volume": 80,
  "position_sec": 45.3,
  "shuffling": false,
  "repeating": true,
  "track": {
    "name": "Bohemian Rhapsody",
    "artist": "Queen",
    "album": "A Night at the Opera",
    "id": "spotify:track:4u7EnebtmKWzUH433cf5Qv",
    "duration_ms": 354947,
    "spotify_url": "spotify:track:4u7EnebtmKWzUH433cf5Qv",
    "artwork_url": "https://...",
    "track_number": 11,
    "starred": false
  }
}
```

### `search tracks` output (array)
```json
[
  {
    "id": "4u7EnebtmKWzUH433cf5Qv",
    "uri": "spotify:track:4u7EnebtmKWzUH433cf5Qv",
    "name": "Bohemian Rhapsody",
    "artist": "Queen",
    "album": "A Night at the Opera",
    "duration_ms": 354947,
    "popularity": 87,
    "explicit": false
  }
]
```
