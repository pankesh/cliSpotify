# cli-anything-spotify

A production-ready CLI harness for Spotify on macOS.

## Installation

```bash
cd agent-harness
pip install -e .
```

Verify:
```bash
which cli-anything-spotify
cli-anything-spotify --version
```

## Quick Start

No authentication needed for local playback control (Spotify must be running):

```bash
cli-anything-spotify playback status
cli-anything-spotify playback play
cli-anything-spotify playback pause
cli-anything-spotify playback next
cli-anything-spotify playback volume 60
cli-anything-spotify playback shuffle on
```

For search, playlists, and library features, set up authentication first.

## Authentication Setup

1. Create a Spotify app at https://developer.spotify.com/dashboard
2. Add `http://localhost:8888/callback` as a Redirect URI in your app settings
3. Run:

```bash
cli-anything-spotify auth login
# Enter your Client ID and Client Secret when prompted
# Open the authorization URL in your browser
# Paste the redirected URL back

cli-anything-spotify auth status   # verify
```

Or use environment variables:
```bash
export SPOTIFY_CLIENT_ID=your_client_id
export SPOTIFY_CLIENT_SECRET=your_client_secret
```

## Commands

### Playback (no auth required — AppleScript)

```bash
cli-anything-spotify playback status         # now playing + player state
cli-anything-spotify playback play           # resume
cli-anything-spotify playback play <uri>     # play specific URI
cli-anything-spotify playback pause
cli-anything-spotify playback toggle         # play/pause
cli-anything-spotify playback next
cli-anything-spotify playback prev
cli-anything-spotify playback volume 80      # 0–100
cli-anything-spotify playback seek 45        # seek to 45s
cli-anything-spotify playback shuffle on
cli-anything-spotify playback repeat off
cli-anything-spotify playback devices        # list Spotify Connect devices (auth)
cli-anything-spotify playback transfer <id>  # transfer to device (auth)
```

### Queue

```bash
cli-anything-spotify queue add spotify:track:4iV5W9uYEdYUVa79Axb7Rh
```

### Search (auth required)

```bash
cli-anything-spotify search tracks "bohemian rhapsody"
cli-anything-spotify search artists "queen" -n 5
cli-anything-spotify search albums "a night at the opera"
cli-anything-spotify search playlists "chill vibes"
cli-anything-spotify search all "jazz"
cli-anything-spotify search recommend --track 4iV5W9uYEdYUVa79Axb7Rh
```

### Playlists (auth required)

```bash
cli-anything-spotify playlist list
cli-anything-spotify playlist show <playlist_id>
cli-anything-spotify playlist create "My Playlist" -d "Description"
cli-anything-spotify playlist add <playlist_id> spotify:track:... spotify:track:...
cli-anything-spotify playlist remove <playlist_id> spotify:track:...
cli-anything-spotify playlist play spotify:playlist:...
```

### Library (auth required)

```bash
cli-anything-spotify library liked
cli-anything-spotify library like <track_id>
cli-anything-spotify library unlike <track_id>
cli-anything-spotify library recent
cli-anything-spotify library top-tracks --range short_term
cli-anything-spotify library top-artists
```

### Interactive REPL

```bash
cli-anything-spotify repl
spotify> playback status
spotify> search tracks dark side of the moon
spotify> playback next
spotify> exit
```

## JSON Output Mode

Add `--json` before any subcommand for machine-readable output:

```bash
cli-anything-spotify --json playback status
cli-anything-spotify --json search tracks "radiohead" | jq '.[0].uri'
cli-anything-spotify --json playlist list | jq '.[] | {name, uri}'
```

## Credentials Storage

Credentials are stored in `~/.config/cli-anything-spotify/`:
- `credentials.json` — Client ID/Secret (chmod 600)
- `.spotify_token_cache` — OAuth token cache (managed by spotipy)
