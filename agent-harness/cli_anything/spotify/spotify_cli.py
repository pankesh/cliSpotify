#!/usr/bin/env python3
"""
cli-anything-spotify — CLI harness for Spotify on macOS.

Architecture:
  - AppleScript bridge   → local playback control (always works if Spotify is open)
  - Spotify Web API      → search, playlists, library (requires OAuth2 setup)

All commands accept --json for machine-readable output.

Quick start:
  cli-anything-spotify playback status
  cli-anything-spotify auth login
  cli-anything-spotify search tracks "bohemian rhapsody"
"""

import sys
import click

from cli_anything.spotify.utils.formatters import (
    output_json, format_status, format_tracks, format_artists,
    format_playlists, format_albums, error, success, info, console,
)


def _handle_error(e: Exception) -> None:
    """Print a context-aware error message based on exception type."""
    try:
        from spotipy.exceptions import SpotifyException
        if isinstance(e, SpotifyException):
            if e.http_status == 401:
                error("Authentication required. Run: cli-anything-spotify auth login")
            elif e.http_status == 403:
                error("Permission denied — Spotify Premium may be required for this action.")
            else:
                error(f"Spotify API error ({e.http_status}): {e.msg}")
            return
    except ImportError:
        pass
    error(str(e))


# ---------------------------------------------------------------------------
# Root CLI
# ---------------------------------------------------------------------------

@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option("0.1.0", prog_name="cli-anything-spotify")
@click.option("--json", "use_json", is_flag=True, default=False,
              help="Output results as JSON (for agent/script use)")
@click.pass_context
def cli(ctx, use_json):
    """CLI harness for Spotify on macOS.

    Controls the Spotify desktop app via AppleScript (local, no auth needed)
    and the Spotify Web API (search/playlists, requires `auth login`).
    """
    ctx.ensure_object(dict)
    ctx.obj["json"] = use_json


# ---------------------------------------------------------------------------
# PLAYBACK group
# ---------------------------------------------------------------------------

@cli.group()
@click.pass_context
def playback(ctx):
    """Control Spotify playback (play, pause, skip, volume, etc.)."""
    pass


@playback.command("status")
@click.pass_context
def playback_status(ctx):
    """Show current track and player state."""
    from cli_anything.spotify.core import applescript as _as
    try:
        status = _as.get_full_status()
        if ctx.obj["json"]:
            output_json(status)
        else:
            format_status(status)
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playback.command("play")
@click.argument("uri", required=False)
@click.pass_context
def playback_play(ctx, uri):
    """Resume playback (or play a specific URI)."""
    from cli_anything.spotify.core import playback as pb
    try:
        result = pb.play(uri)
        if ctx.obj["json"]:
            output_json(result)
        else:
            success(f"Playing{' ' + uri if uri else ''}")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playback.command("pause")
@click.pass_context
def playback_pause(ctx):
    """Pause playback."""
    from cli_anything.spotify.core import playback as pb
    try:
        result = pb.pause()
        if ctx.obj["json"]:
            output_json(result)
        else:
            success("Paused")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playback.command("toggle")
@click.pass_context
def playback_toggle(ctx):
    """Toggle play/pause."""
    from cli_anything.spotify.core import playback as pb
    try:
        result = pb.toggle()
        if ctx.obj["json"]:
            output_json(result)
        else:
            success(f"Playback: {result['new_state']}")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playback.command("next")
@click.pass_context
def playback_next(ctx):
    """Skip to next track."""
    from cli_anything.spotify.core import playback as pb
    try:
        result = pb.next_track()
        if ctx.obj["json"]:
            output_json(result)
        else:
            success("Skipped to next track")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playback.command("prev")
@click.pass_context
def playback_prev(ctx):
    """Go to previous track."""
    from cli_anything.spotify.core import playback as pb
    try:
        result = pb.previous_track()
        if ctx.obj["json"]:
            output_json(result)
        else:
            success("Went to previous track")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playback.command("volume")
@click.argument("level", type=click.IntRange(0, 100))
@click.pass_context
def playback_volume(ctx, level):
    """Set volume (0–100)."""
    from cli_anything.spotify.core import playback as pb
    try:
        result = pb.set_volume(level)
        if ctx.obj["json"]:
            output_json(result)
        else:
            success(f"Volume set to {level}%")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playback.command("seek")
@click.argument("position", type=float)
@click.pass_context
def playback_seek(ctx, position):
    """Seek to POSITION (in seconds)."""
    from cli_anything.spotify.core import playback as pb
    try:
        result = pb.seek(position)
        if ctx.obj["json"]:
            output_json(result)
        else:
            success(f"Seeked to {position:.1f}s")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playback.command("shuffle")
@click.argument("state", type=click.Choice(["on", "off"]))
@click.pass_context
def playback_shuffle(ctx, state):
    """Enable or disable shuffle (on/off)."""
    from cli_anything.spotify.core import playback as pb
    try:
        enabled = state == "on"
        result = pb.set_shuffle(enabled)
        if ctx.obj["json"]:
            output_json(result)
        else:
            success(f"Shuffle {'enabled' if enabled else 'disabled'}")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playback.command("repeat")
@click.argument("state", type=click.Choice(["on", "off"]))
@click.pass_context
def playback_repeat(ctx, state):
    """Enable or disable repeat (on/off)."""
    from cli_anything.spotify.core import playback as pb
    try:
        enabled = state == "on"
        result = pb.set_repeat(enabled)
        if ctx.obj["json"]:
            output_json(result)
        else:
            success(f"Repeat {'enabled' if enabled else 'disabled'}")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playback.command("devices")
@click.pass_context
def playback_devices(ctx):
    """List available Spotify Connect devices (requires auth)."""
    from cli_anything.spotify.core import playback as pb
    try:
        devices = pb.get_devices()
        if ctx.obj["json"]:
            output_json(devices)
        else:
            if not devices:
                info("No devices found.")
                return
            for d in devices:
                active = " [green]● ACTIVE[/green]" if d["is_active"] else ""
                console.print(f"  [{d['type']}] {d['name']}{active}  [dim]{d['id']}[/dim]  vol={d['volume']}%")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playback.command("transfer")
@click.argument("device_id")
@click.pass_context
def playback_transfer(ctx, device_id):
    """Transfer playback to DEVICE_ID (requires auth)."""
    from cli_anything.spotify.core import playback as pb
    try:
        result = pb.transfer_playback(device_id)
        if ctx.obj["json"]:
            output_json(result)
        else:
            success(f"Transferred playback to {device_id}")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


# ---------------------------------------------------------------------------
# QUEUE group
# ---------------------------------------------------------------------------

@cli.group()
@click.pass_context
def queue(ctx):
    """Manage the playback queue (requires auth)."""
    pass


@queue.command("add")
@click.argument("uri")
@click.pass_context
def queue_add(ctx, uri):
    """Add a track URI to the queue."""
    from cli_anything.spotify.core import playback as pb
    try:
        result = pb.add_to_queue(uri)
        if ctx.obj["json"]:
            output_json(result)
        else:
            success(f"Added {uri} to queue")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


# ---------------------------------------------------------------------------
# SEARCH group
# ---------------------------------------------------------------------------

@cli.group()
@click.pass_context
def search(ctx):
    """Search Spotify (requires auth)."""
    pass


@search.command("tracks")
@click.argument("query")
@click.option("--limit", "-n", default=10, show_default=True, help="Number of results")
@click.pass_context
def search_tracks(ctx, query, limit):
    """Search for tracks."""
    from cli_anything.spotify.core import search as s
    try:
        tracks = s.search_tracks(query, limit=limit)
        if ctx.obj["json"]:
            output_json(tracks)
        else:
            format_tracks(tracks, title=f'Tracks: "{query}"')
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@search.command("artists")
@click.argument("query")
@click.option("--limit", "-n", default=10, show_default=True)
@click.pass_context
def search_artists(ctx, query, limit):
    """Search for artists."""
    from cli_anything.spotify.core import search as s
    try:
        artists = s.search_artists(query, limit=limit)
        if ctx.obj["json"]:
            output_json(artists)
        else:
            format_artists(artists, title=f'Artists: "{query}"')
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@search.command("albums")
@click.argument("query")
@click.option("--limit", "-n", default=10, show_default=True)
@click.pass_context
def search_albums(ctx, query, limit):
    """Search for albums."""
    from cli_anything.spotify.core import search as s
    try:
        albums = s.search_albums(query, limit=limit)
        if ctx.obj["json"]:
            output_json(albums)
        else:
            format_albums(albums, title=f'Albums: "{query}"')
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@search.command("playlists")
@click.argument("query")
@click.option("--limit", "-n", default=10, show_default=True)
@click.pass_context
def search_playlists(ctx, query, limit):
    """Search for playlists."""
    from cli_anything.spotify.core import search as s
    try:
        playlists = s.search_playlists(query, limit=limit)
        if ctx.obj["json"]:
            output_json(playlists)
        else:
            format_playlists(playlists, title=f'Playlists: "{query}"')
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@search.command("all")
@click.argument("query")
@click.option("--limit", "-n", default=5, show_default=True)
@click.pass_context
def search_all(ctx, query, limit):
    """Search across tracks, artists, albums, and playlists."""
    from cli_anything.spotify.core import search as s
    try:
        results = s.search_all(query, limit=limit)
        if ctx.obj["json"]:
            output_json(results)
        else:
            format_tracks(results["tracks"], title="Tracks")
            format_artists(results["artists"], title="Artists")
            format_albums(results["albums"], title="Albums")
            format_playlists(results["playlists"], title="Playlists")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@search.command("recommend")
@click.option("--track", multiple=True, help="Seed track ID (up to 5 total seeds)")
@click.option("--artist", multiple=True, help="Seed artist ID")
@click.option("--genre", multiple=True, help="Seed genre")
@click.option("--limit", "-n", default=10, show_default=True)
@click.pass_context
def search_recommend(ctx, track, artist, genre, limit):
    """Get track recommendations from seeds."""
    from cli_anything.spotify.core import search as s
    try:
        tracks = s.get_recommendations(
            seed_tracks=list(track),
            seed_artists=list(artist),
            seed_genres=list(genre),
            limit=limit,
        )
        if ctx.obj["json"]:
            output_json(tracks)
        else:
            format_tracks(tracks, title="Recommendations")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


# ---------------------------------------------------------------------------
# PLAYLIST group
# ---------------------------------------------------------------------------

@cli.group()
@click.pass_context
def playlist(ctx):
    """Manage playlists and your library (requires auth)."""
    pass


@playlist.command("list")
@click.option("--limit", "-n", default=50, show_default=True)
@click.pass_context
def playlist_list(ctx, limit):
    """List your playlists."""
    from cli_anything.spotify.core import playlist as pl
    try:
        playlists = pl.get_user_playlists(limit=limit)
        if ctx.obj["json"]:
            output_json(playlists)
        else:
            format_playlists(playlists, title="Your Playlists")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playlist.command("show")
@click.argument("playlist_id")
@click.option("--limit", "-n", default=50, show_default=True, help="Max tracks to show")
@click.pass_context
def playlist_show(ctx, playlist_id, limit):
    """Show playlist details and tracks."""
    from cli_anything.spotify.core import playlist as pl
    try:
        data = pl.get_playlist(playlist_id, tracks_limit=limit)
        if ctx.obj["json"]:
            output_json(data)
        else:
            console.print(f"\n[bold]{data['name']}[/bold]  by [cyan]{data['owner']}[/cyan]")
            if data.get("description"):
                console.print(f"[dim]{data['description']}[/dim]")
            console.print(f"[dim]{data['total_tracks']} tracks  ·  URI: {data['uri']}[/dim]\n")
            format_tracks(data.get("tracks", []))
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playlist.command("create")
@click.argument("name")
@click.option("--description", "-d", default="", help="Playlist description")
@click.option("--public", is_flag=True, default=False, help="Make playlist public")
@click.pass_context
def playlist_create(ctx, name, description, public):
    """Create a new playlist."""
    from cli_anything.spotify.core import playlist as pl
    try:
        data = pl.create_playlist(name, description=description, public=public)
        if ctx.obj["json"]:
            output_json(data)
        else:
            success(f"Created playlist '{data['name']}'  URI: {data['uri']}")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playlist.command("add")
@click.argument("playlist_id")
@click.argument("uris", nargs=-1, required=True)
@click.pass_context
def playlist_add(ctx, playlist_id, uris):
    """Add track URIs to a playlist."""
    from cli_anything.spotify.core import playlist as pl
    try:
        result = pl.add_tracks_to_playlist(playlist_id, list(uris))
        if ctx.obj["json"]:
            output_json(result)
        else:
            success(f"Added {len(uris)} track(s) to playlist {playlist_id}")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playlist.command("remove")
@click.argument("playlist_id")
@click.argument("uris", nargs=-1, required=True)
@click.pass_context
def playlist_remove(ctx, playlist_id, uris):
    """Remove track URIs from a playlist."""
    from cli_anything.spotify.core import playlist as pl
    try:
        result = pl.remove_tracks_from_playlist(playlist_id, list(uris))
        if ctx.obj["json"]:
            output_json(result)
        else:
            success(f"Removed {len(uris)} track(s) from playlist {playlist_id}")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@playlist.command("play")
@click.argument("uri")
@click.pass_context
def playlist_play(ctx, uri):
    """Play a playlist URI in the local Spotify app."""
    from cli_anything.spotify.core import playlist as pl
    try:
        result = pl.play_playlist(uri)
        if ctx.obj["json"]:
            output_json(result)
        else:
            success(f"Playing playlist {uri}")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


# ---------------------------------------------------------------------------
# LIBRARY group
# ---------------------------------------------------------------------------

@cli.group()
@click.pass_context
def library(ctx):
    """Browse your Spotify library (requires auth)."""
    pass


@library.command("liked")
@click.option("--limit", "-n", default=20, show_default=True)
@click.option("--offset", default=0, show_default=True)
@click.pass_context
def library_liked(ctx, limit, offset):
    """Show your liked/saved tracks."""
    from cli_anything.spotify.core import playlist as pl
    try:
        tracks = pl.get_liked_songs(limit=limit, offset=offset)
        if ctx.obj["json"]:
            output_json(tracks)
        else:
            format_tracks(tracks, title="Liked Songs")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@library.command("like")
@click.argument("track_id")
@click.pass_context
def library_like(ctx, track_id):
    """Like (save) a track by ID."""
    from cli_anything.spotify.core import playlist as pl
    try:
        result = pl.like_track(track_id)
        if ctx.obj["json"]:
            output_json(result)
        else:
            success(f"Liked track {track_id}")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@library.command("unlike")
@click.argument("track_id")
@click.pass_context
def library_unlike(ctx, track_id):
    """Remove (unlike) a saved track by ID."""
    from cli_anything.spotify.core import playlist as pl
    try:
        result = pl.unlike_track(track_id)
        if ctx.obj["json"]:
            output_json(result)
        else:
            success(f"Unliked track {track_id}")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@library.command("recent")
@click.option("--limit", "-n", default=20, show_default=True)
@click.pass_context
def library_recent(ctx, limit):
    """Show recently played tracks."""
    from cli_anything.spotify.core import playlist as pl
    try:
        tracks = pl.get_recently_played(limit=limit)
        if ctx.obj["json"]:
            output_json(tracks)
        else:
            format_tracks(tracks, title="Recently Played")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@library.command("top-tracks")
@click.option("--range", "time_range",
              type=click.Choice(["short_term", "medium_term", "long_term"]),
              default="medium_term", show_default=True)
@click.option("--limit", "-n", default=20, show_default=True)
@click.pass_context
def library_top_tracks(ctx, time_range, limit):
    """Show your top tracks (short/medium/long term)."""
    from cli_anything.spotify.core import playlist as pl
    try:
        tracks = pl.get_top_tracks(time_range=time_range, limit=limit)
        if ctx.obj["json"]:
            output_json(tracks)
        else:
            format_tracks(tracks, title=f"Top Tracks ({time_range})")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@library.command("top-artists")
@click.option("--range", "time_range",
              type=click.Choice(["short_term", "medium_term", "long_term"]),
              default="medium_term", show_default=True)
@click.option("--limit", "-n", default=20, show_default=True)
@click.pass_context
def library_top_artists(ctx, time_range, limit):
    """Show your top artists."""
    from cli_anything.spotify.core import playlist as pl
    try:
        artists = pl.get_top_artists(time_range=time_range, limit=limit)
        if ctx.obj["json"]:
            output_json(artists)
        else:
            format_artists(artists, title=f"Top Artists ({time_range})")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


# ---------------------------------------------------------------------------
# AUTH group
# ---------------------------------------------------------------------------

@cli.group()
@click.pass_context
def auth(ctx):
    """Manage Spotify API authentication."""
    pass


@auth.command("login")
@click.option("--client-id", envvar="SPOTIFY_CLIENT_ID", prompt=True,
              help="Your Spotify app's Client ID")
@click.option("--client-secret", envvar="SPOTIFY_CLIENT_SECRET", prompt=True, hide_input=True,
              help="Your Spotify app's Client Secret")
@click.option("--redirect-uri", default="http://localhost:8888/callback", show_default=True)
@click.pass_context
def auth_login(ctx, client_id, client_secret, redirect_uri):
    """Configure credentials and authenticate with Spotify.

    Create an app at https://developer.spotify.com/dashboard and add
    the redirect URI to the allowed redirect URIs list.
    """
    from cli_anything.spotify.core.auth import initiate_auth_flow, complete_auth_flow
    try:
        auth_url = initiate_auth_flow(client_id, client_secret, redirect_uri)
        console.print("\n[bold]Open this URL in your browser to authorize:[/bold]")
        console.print(f"[cyan]{auth_url}[/cyan]\n")
        console.print("After authorizing, you'll be redirected to a URL starting with:")
        console.print(f"[dim]{redirect_uri}[/dim]\n")
        response_url = click.prompt("Paste the full redirected URL here")
        result = complete_auth_flow(response_url)
        if ctx.obj["json"]:
            output_json(result)
        else:
            success("Authenticated successfully!")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@auth.command("logout")
@click.pass_context
def auth_logout(ctx):
    """Remove stored credentials and token cache."""
    from cli_anything.spotify.core.auth import clear_credentials
    try:
        clear_credentials()
        if ctx.obj["json"]:
            output_json({"action": "logout", "success": True})
        else:
            success("Logged out and credentials cleared")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


@auth.command("status")
@click.pass_context
def auth_status(ctx):
    """Show authentication status."""
    from cli_anything.spotify.core.auth import get_auth_status
    try:
        status_data = get_auth_status()
        if ctx.obj["json"]:
            output_json(status_data)
        else:
            creds_ok = status_data["credentials_configured"]
            token_ok = status_data["token_cached"]
            console.print(f"  Credentials: {'[green]configured[/green]' if creds_ok else '[red]not set[/red]'}")
            console.print(f"  Token cache: {'[green]present[/green]' if token_ok else '[yellow]missing[/yellow]'}")
            user = status_data.get("user", {})
            if user:
                console.print(f"  Logged in as: [cyan]{user.get('display_name')}[/cyan]  ({user.get('email')})")
                console.print(f"  Account type: [dim]{user.get('product')}[/dim]")
            if not creds_ok:
                info("Run: cli-anything-spotify auth login")
            elif status_data.get("token_error"):
                info(f"Token validation failed: {status_data['token_error']}")
    except Exception as e:
        _handle_error(e)
        sys.exit(1)


# ---------------------------------------------------------------------------
# REPL
# ---------------------------------------------------------------------------

@cli.command("repl")
@click.pass_context
def repl_cmd(ctx):
    """Interactive REPL for Spotify control."""
    from prompt_toolkit import PromptSession
    from prompt_toolkit.history import InMemoryHistory
    from prompt_toolkit.completion import WordCompleter
    import shlex

    COMMANDS = [
        "playback status", "playback play", "playback pause", "playback toggle",
        "playback next", "playback prev", "playback volume", "playback seek",
        "playback shuffle on", "playback shuffle off",
        "playback repeat on", "playback repeat off",
        "playback devices",
        "queue add",
        "search tracks", "search artists", "search albums", "search playlists", "search all",
        "playlist list", "playlist show", "playlist create", "playlist play",
        "library liked", "library recent", "library top-tracks", "library top-artists",
        "auth status",
        "exit", "quit", "help",
    ]
    completer = WordCompleter(COMMANDS, ignore_case=True)
    session = PromptSession(history=InMemoryHistory(), completer=completer)

    console.print("[bold green]cli-anything-spotify REPL[/bold green]  (type 'exit' to quit, Tab to complete)")

    while True:
        try:
            line = session.prompt("spotify> ").strip()
        except (KeyboardInterrupt, EOFError):
            break

        if not line:
            continue
        if line in ("exit", "quit", "q"):
            break
        if line == "help":
            console.print("[dim]Commands:[/dim] " + "  ".join(COMMANDS))
            continue

        try:
            args = shlex.split(line)
            json_flag = ["--json"] if ctx.obj.get("json") else []
            cli.main(json_flag + args, standalone_mode=False, obj={"json": ctx.obj.get("json", False)})
        except SystemExit:
            pass
        except click.exceptions.UsageError as e:
            error(str(e))
        except Exception as e:
            _handle_error(e)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    cli(obj={})


if __name__ == "__main__":
    main()
