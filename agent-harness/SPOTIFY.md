# SPOTIFY.md — Standard Operating Procedures

This document describes the architecture and operational procedures for the
`cli-anything-spotify` harness targeting Spotify 1.2.x on macOS.

## Architecture

### Two-Layer Control

```
┌──────────────────────────────────────────────────────────┐
│  CLI (Click)  cli-anything-spotify                       │
├─────────────────────────┬────────────────────────────────┤
│  AppleScript Bridge     │  Spotify Web API (spotipy)     │
│  core/applescript.py    │  core/auth.py + search/playlist│
│  osascript subprocess   │  OAuth2, REST, spotipy>=2.22   │
├─────────────────────────┼────────────────────────────────┤
│  Always available if    │  Requires credentials:         │
│  Spotify.app is open    │  SPOTIFY_CLIENT_ID + SECRET    │
│                         │  or `auth login` flow          │
├─────────────────────────┼────────────────────────────────┤
│  playback control       │  search, playlists, library,   │
│  volume, seek,          │  queue, devices, transfer,     │
│  shuffle, repeat,       │  recommendations, liked songs, │
│  play URI               │  top tracks/artists            │
└─────────────────────────┴────────────────────────────────┘
```

### Key Spotify Identifiers

All Spotify resources use URIs in the format `spotify:<type>:<id>`:
- Track:    `spotify:track:4iV5W9uYEdYUVa79Axb7Rh`
- Album:    `spotify:album:6dVIqQ8qmQ5GBnJ9shOYGE`
- Artist:   `spotify:artist:4Z8W4fKeB5YxbusRsdQVPb`
- Playlist: `spotify:playlist:37i9dQZF1DXcBWIGoYBM5M`

The AppleScript bridge accepts URIs for `play_uri()` to play any resource.

### AppleScript Properties Available

| Property        | Type    | Writable |
|----------------|---------|----------|
| player state   | string  | no       |
| sound volume   | integer | yes (0–100) |
| player position| real    | yes (seconds) |
| shuffling      | boolean | yes      |
| repeating      | boolean | yes      |
| current track  | object  | no       |

Track properties: name, artist, album, id, duration (ms), spotify url, artwork url, track number, disc number, starred.

### AppleScript Commands

```applescript
tell application "Spotify"
    play              -- resume
    pause             -- pause
    playpause         -- toggle
    next track        -- skip forward
    previous track    -- skip back
    play track "uri"  -- play URI
end tell
```

## Credential Configuration

### Developer Dashboard Setup

1. Go to https://developer.spotify.com/dashboard
2. Create an app (name anything, description anything)
3. In app settings → Add Redirect URI: `http://localhost:8888/callback`
4. Copy Client ID and Client Secret

### Credential Storage

```
~/.config/cli-anything-spotify/
├── credentials.json          # { client_id, client_secret, redirect_uri }
└── .spotify_token_cache      # spotipy token cache (JSON, auto-managed)
```

Override with env vars:
```bash
SPOTIFY_CLIENT_ID=xxx SPOTIFY_CLIENT_SECRET=yyy cli-anything-spotify auth status
```

## Common Workflows

### Playing a searched track

```bash
# Find the URI
URI=$(cli-anything-spotify --json search tracks "hotel california" -n 1 | python3 -c "import sys,json; print(json.load(sys.stdin)[0]['uri'])")
# Play it
cli-anything-spotify playback play "$URI"
```

### Creating a playlist from search results

```bash
# Create playlist
PL_URI=$(cli-anything-spotify --json playlist create "My CLI Playlist" | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")
# Search and add tracks
TRACK=$(cli-anything-spotify --json search tracks "stairway to heaven" -n 1 | python3 -c "import sys,json; print(json.load(sys.stdin)[0]['uri'])")
cli-anything-spotify playlist add "$PL_URI" "$TRACK"
```

### Monitoring now-playing

```bash
watch -n 5 cli-anything-spotify playback status
```

## Error Handling

| Error | Cause | Fix |
|-------|-------|-----|
| `AppleScript error` | Spotify not running | Launch Spotify.app |
| `credentials not configured` | No auth setup | Run `auth login` |
| `Token expired` | OAuth token stale | Run `auth login` again (spotipy auto-refreshes) |
| `Restriction violated` | Premium required for queue | Upgrade to Spotify Premium |
| `No active device` | No Spotify Connect device active | Open Spotify and start playing |

## Limitations

- AppleScript control requires Spotify to be running on macOS (no remote control).
- Queue management via Web API requires Spotify Premium.
- The Web API rate limits to ~100 requests/minute per app.
- `play track` via AppleScript does not support playlist context (plays track in isolation).
