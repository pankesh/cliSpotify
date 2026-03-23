# cli-anything-spotify

A command-line interface for Spotify on macOS. Control playback, search for music, manage playlists, and browse your library — all from the terminal.

- **No auth needed** for playback control (play, pause, skip, volume, shuffle) — uses macOS AppleScript to talk directly to the Spotify desktop app
- **Auth required** for search, playlists, and library features — uses the Spotify Web API

---

## Requirements

- macOS (AppleScript dependency)
- Spotify desktop app installed and running
- Python 3.9+

---

## Installation

```bash
git clone <this-repo>
cd cliSpotify/agent-harness
pip install -e .
```

Verify:

```bash
which cli-anything-spotify
cli-anything-spotify --version
```

---

## Spotify Developer Setup (for search, playlists, library)

You need a free Spotify developer app to get API credentials.

1. Go to [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) and log in with your Spotify account
2. Click **Create app**
3. Fill in any name and description
4. Under **Redirect URIs**, add: `http://127.0.0.1:8888/callback` — click **Add**, then **Save**
5. Your **Client ID** and **Client Secret** are shown on the app's overview page

### Authenticate

```bash
cli-anything-spotify auth login --redirect-uri http://127.0.0.1:8888/callback
```

You'll be prompted for your Client ID and Client Secret, then given a URL to open in your browser. After approving access, paste the redirected URL back into the terminal.

```bash
cli-anything-spotify auth status   # confirm it worked
```

Credentials are stored at `~/.config/cli-anything-spotify/credentials.json`.

### Using environment variables instead

```bash
export SPOTIFY_CLIENT_ID=your_client_id
export SPOTIFY_CLIENT_SECRET=your_client_secret
```

---

## Playback Control

These commands work without any authentication — Spotify just needs to be open.

```bash
cli-anything-spotify playback status        # now playing, volume, shuffle, repeat
cli-anything-spotify playback play          # resume
cli-anything-spotify playback pause
cli-anything-spotify playback toggle        # play/pause
cli-anything-spotify playback next
cli-anything-spotify playback prev
cli-anything-spotify playback volume 70     # 0–100
cli-anything-spotify playback seek 45       # jump to 45 seconds
cli-anything-spotify playback shuffle on
cli-anything-spotify playback shuffle off
cli-anything-spotify playback repeat on
cli-anything-spotify playback repeat off
```

Play a specific track, album, or playlist by URI:

```bash
cli-anything-spotify playback play spotify:track:4u7EnebtmKWzUH433cf5Qv
cli-anything-spotify playback play spotify:playlist:37i9dQZF1DXcBWIGoYBM5M
```

### Spotify Connect devices (auth required)

```bash
cli-anything-spotify playback devices              # list available devices
cli-anything-spotify playback transfer <device_id> # move playback to a device
```

---

## Queue

Requires auth and a Spotify Premium account.

```bash
cli-anything-spotify queue add spotify:track:4u7EnebtmKWzUH433cf5Qv
```

---

## Search

All search commands require auth.

```bash
cli-anything-spotify search tracks "bohemian rhapsody"
cli-anything-spotify search artists "queen"
cli-anything-spotify search albums "a night at the opera"
cli-anything-spotify search playlists "chill vibes"
cli-anything-spotify search all "radiohead"          # all types at once
cli-anything-spotify search tracks "dark side" -n 5  # limit results
```

### Recommendations

```bash
cli-anything-spotify search recommend --track 4u7EnebtmKWzUH433cf5Qv
cli-anything-spotify search recommend --artist 1dfeR4HaWDbWqFHLkxsg1d
cli-anything-spotify search recommend --genre "indie rock" -n 10
```

---

## Playlists

Requires auth.

```bash
cli-anything-spotify playlist list                       # your playlists
cli-anything-spotify playlist show <playlist_id>         # tracks in a playlist
cli-anything-spotify playlist create "My Playlist"
cli-anything-spotify playlist create "My Playlist" -d "Description" --public
cli-anything-spotify playlist add <playlist_id> spotify:track:...
cli-anything-spotify playlist remove <playlist_id> spotify:track:...
cli-anything-spotify playlist play spotify:playlist:...  # play via local app
```

---

## Library

Requires auth.

```bash
cli-anything-spotify library liked                        # liked/saved songs
cli-anything-spotify library liked -n 50                  # show 50
cli-anything-spotify library like <track_id>              # save a track
cli-anything-spotify library unlike <track_id>
cli-anything-spotify library recent                       # recently played
cli-anything-spotify library top-tracks                   # your top tracks (6 months)
cli-anything-spotify library top-tracks --range short_term  # last 4 weeks
cli-anything-spotify library top-tracks --range long_term   # all time
cli-anything-spotify library top-artists
```

---

## Interactive REPL

```bash
cli-anything-spotify repl
```

```
spotify> playback status
spotify> search tracks dark side of the moon
spotify> playback next
spotify> playback volume 60
spotify> exit
```

Tab completion and command history are supported.

---

## JSON Output

Add `--json` before any subcommand to get machine-readable output — useful for scripting or piping into other tools.

```bash
cli-anything-spotify --json playback status
cli-anything-spotify --json search tracks "hotel california" -n 5
cli-anything-spotify --json playlist list
```

### Examples with jq

```bash
# Get the URI of the first search result
cli-anything-spotify --json search tracks "yesterday beatles" -n 1 \
  | python3 -c "import sys,json; print(json.load(sys.stdin)[0]['uri'])"

# Search then play immediately
URI=$(cli-anything-spotify --json search tracks "stairway to heaven" -n 1 \
  | python3 -c "import sys,json; print(json.load(sys.stdin)[0]['uri'])")
cli-anything-spotify playback play "$URI"

# List playlists and show names + URIs
cli-anything-spotify --json playlist list \
  | python3 -c "import sys,json; [print(p['name'], p['uri']) for p in json.load(sys.stdin)]"
```

---

## Common Workflows

### Search for a song and add it to the queue

```bash
cli-anything-spotify search tracks "song name"
# copy the URI from the last column
cli-anything-spotify queue add spotify:track:XXXXXXXXXXXXXXXXXXXXXXXX
```

### Create a playlist and fill it from search results

```bash
# Create the playlist
cli-anything-spotify playlist create "Road Trip"

# Get its ID
cli-anything-spotify --json playlist list \
  | python3 -c "import sys,json; [print(p['id'], p['name']) for p in json.load(sys.stdin)]"

# Search and add tracks
cli-anything-spotify playlist add <playlist_id> \
  spotify:track:AAA \
  spotify:track:BBB \
  spotify:track:CCC
```

### Monitor now playing

```bash
watch -n 5 cli-anything-spotify playback status
```

---

## Auth Commands

```bash
cli-anything-spotify auth login    # set up credentials
cli-anything-spotify auth status   # check auth state and logged-in user
cli-anything-spotify auth logout   # remove credentials and token cache
```

---

## Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| `AppleScript error` | Spotify not running | Open Spotify.app |
| `credentials not configured` | No auth setup | Run `auth login` |
| `No active device` | Spotify not playing on any device | Open Spotify and start playing |
| `Restriction violated` | Premium required for queue | Upgrade to Spotify Premium |
| Redirect URI error in dashboard | Using `http://localhost` | Use `http://127.0.0.1:8888/callback` instead |
