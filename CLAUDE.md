# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

`cli-anything-spotify` — a CLI harness for Spotify on macOS, wrapping both the AppleScript interface (local playback) and the Spotify Web API (search, playlists, library).

## Build & Install

```bash
cd agent-harness
pip install --break-system-packages -e .
which cli-anything-spotify   # verify: /opt/homebrew/bin/cli-anything-spotify
```

## Run Tests

```bash
cd agent-harness

# Unit tests (fast, no external deps)
python3 -m pytest cli_anything/spotify/tests/test_core.py -v

# E2E tests — AppleScript (Spotify.app must be running)
python3 -m pytest cli_anything/spotify/tests/test_full_e2e.py -v

# All tests
python3 -m pytest cli_anything/spotify/tests/ -v

# Web API E2E (requires credentials)
SPOTIFY_E2E_SKIP_API=0 SPOTIFY_CLIENT_ID=xxx SPOTIFY_CLIENT_SECRET=yyy \
  python3 -m pytest cli_anything/spotify/tests/test_full_e2e.py -v
```

## Architecture

Two-layer design inside `agent-harness/cli_anything/spotify/`:

```
core/
  applescript.py   — macOS AppleScript bridge via osascript subprocess
                     (no auth required, Spotify.app must be running)
  auth.py          — Spotify OAuth2 via spotipy; stores in ~/.config/cli-anything-spotify/
  playback.py      — wraps applescript.py + Web API for queue/device management
  search.py        — Spotify Web API search (tracks, artists, albums, playlists, recommendations)
  playlist.py      — playlist CRUD, liked songs, recently played, top tracks/artists

utils/
  formatters.py    — rich-based terminal output + output_json() for --json mode

spotify_cli.py     — Click CLI entry point; groups: playback, queue, search, playlist, library, auth, repl
```

The `cli_anything/` directory has **no `__init__.py`** (PEP 420 namespace package). Only `cli_anything/spotify/` has `__init__.py`.

## Key Design Points

- All commands accept `--json` (as a root-level flag before the subcommand) for machine-readable output
- AppleScript commands work without auth; Web API commands require `auth login`
- Spotify URIs are the primary identifier: `spotify:track:ID`, `spotify:playlist:ID`, etc.
- AppleScript `id of track` returns the full URI form (`spotify:track:...`), not a bare ID
- Volume reporting has ±2 tolerance (Spotify rounds internally)
- Credentials stored at `~/.config/cli-anything-spotify/credentials.json` (chmod 600)

## Mock Patch Targets

When writing tests, patch at the import site, not the definition site:
- `cli_anything.spotify.core.search.get_client` (not `auth.get_client`)
- `cli_anything.spotify.core.playlist.get_client`
- `cli_anything.spotify.core.playback.get_client`

## Entry Point

`setup.py` uses `find_namespace_packages(include=["cli_anything.*"])` and registers:
```
cli-anything-spotify = cli_anything.spotify.spotify_cli:main
```

## Swarm Coordination (Default Workflow)

All multi-step or parallel tasks use Claude Flow swarm coordination:

1. **I act as coordinator** — present a plan to the user for approval before any work starts
2. **`mcp__claude-flow__swarm_init`** — create a named hierarchical swarm
3. **`mcp__claude-flow__agent_spawn`** — spawn specialized workers with `mode: bypassPermissions` so file edits don't re-prompt the user (approval was given at plan stage)
4. **`mcp__claude-flow__memory_store/retrieve`** — agents share state and avoid file conflicts through the swarm memory bus
5. **`mcp__claude-flow__swarm_status`** — I monitor progress and report a clean summary; the user never sees raw sub-agent noise

### When to use this pattern
- Code reviews → fix cycles (review swarm feeds directly into fix swarm)
- Any task decomposed into 3+ parallel file edits
- Tasks where sub-agent coordination or state sharing is needed

### Swarm topology
- `hierarchical` + `specialized` strategy for most tasks
- Max 10 agents; coordinator is always the main Claude session
