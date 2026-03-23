"""
Output formatting utilities: human-readable text tables and JSON output.
All CLI commands call these to produce consistent output.
"""

import json
import sys
from typing import Any, Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box


console = Console()
err_console = Console(stderr=True)


def output_json(data: Any, indent: int = 2) -> None:
    """Print data as JSON to stdout."""
    print(json.dumps(data, indent=indent, default=str))


def format_duration(ms: Optional[int]) -> str:
    """Convert milliseconds to mm:ss string."""
    if not ms:
        return "0:00"
    total_sec = ms // 1000
    minutes = total_sec // 60
    seconds = total_sec % 60
    return f"{minutes}:{seconds:02d}"


def format_status(status: dict) -> None:
    """Pretty-print the current playback status."""
    track = status.get("track", {})
    state = status.get("state", "unknown")

    state_icon = "▶" if state == "playing" else "⏸" if state == "paused" else "⏹"
    state_color = "green" if state == "playing" else "yellow" if state == "paused" else "dim"

    if track:
        title = track.get("name", "Unknown")
        artist = track.get("artist", "Unknown")
        album = track.get("album", "")
        duration_ms = track.get("duration_ms", 0)
        pos_sec = status.get("position_sec", 0)

        # progress
        duration_sec = duration_ms // 1000
        progress = ""
        if duration_sec > 0:
            pct = int((pos_sec / duration_sec) * 20)
            bar = "█" * pct + "░" * (20 - pct)
            elapsed = format_duration(int(pos_sec) * 1000)
            total = format_duration(duration_ms)
            progress = f"[dim]{elapsed}[/dim] [{bar}] [dim]{total}[/dim]"

        panel_content = (
            f"[bold]{title}[/bold]\n"
            f"[cyan]{artist}[/cyan]"
            + (f"  ·  [dim]{album}[/dim]" if album else "")
            + (f"\n{progress}" if progress else "")
        )
        panel = Panel(
            panel_content,
            title=f"[{state_color}]{state_icon}  {state.upper()}[/{state_color}]",
            border_style=state_color,
            expand=False,
        )
        console.print(panel)
    else:
        console.print(f"[{state_color}]{state_icon}  {state.upper()}[/{state_color}] — No track loaded")

    # player settings row
    vol = status.get("volume", 0)
    shuffle = "🔀 ON" if status.get("shuffling") else "🔀 off"
    repeat = "🔁 ON" if status.get("repeating") else "🔁 off"
    console.print(f"  [dim]Vol:[/dim] {vol}%   {shuffle}   {repeat}")


def format_tracks(tracks: list, title: str = "Tracks") -> None:
    """Print a list of track dicts as a rich table."""
    if not tracks:
        console.print("[dim]No tracks found.[/dim]")
        return

    table = Table(title=title, box=box.SIMPLE, show_lines=False)
    table.add_column("#", style="dim", width=4, no_wrap=True)
    table.add_column("Title", style="bold", max_width=40)
    table.add_column("Artist", style="cyan", max_width=25)
    table.add_column("Album", style="dim", max_width=25)
    table.add_column("Dur", justify="right", width=6)
    table.add_column("URI", style="dim", no_wrap=True)

    for i, t in enumerate(tracks, 1):
        table.add_row(
            str(i),
            t.get("name", ""),
            t.get("artist", ""),
            t.get("album", ""),
            format_duration(t.get("duration_ms", 0)),
            t.get("uri", ""),
        )
    console.print(table)


def format_artists(artists: list, title: str = "Artists") -> None:
    """Print a list of artist dicts as a rich table."""
    if not artists:
        console.print("[dim]No artists found.[/dim]")
        return

    table = Table(title=title, box=box.SIMPLE)
    table.add_column("#", style="dim", width=4)
    table.add_column("Name", style="bold", max_width=35)
    table.add_column("Genres", style="cyan", max_width=40)
    table.add_column("Followers", justify="right")
    table.add_column("URI", style="dim", max_width=30)

    for i, a in enumerate(artists, 1):
        genres = ", ".join(a.get("genres", [])[:3])
        followers = f"{a.get('followers', 0):,}"
        table.add_row(str(i), a.get("name", ""), genres, followers, a.get("uri", ""))
    console.print(table)


def format_playlists(playlists: list, title: str = "Playlists") -> None:
    """Print a list of playlist dicts as a rich table."""
    if not playlists:
        console.print("[dim]No playlists found.[/dim]")
        return

    table = Table(title=title, box=box.SIMPLE)
    table.add_column("#", style="dim", width=4)
    table.add_column("Name", style="bold", max_width=40)
    table.add_column("Owner", style="cyan", max_width=20)
    table.add_column("Tracks", justify="right", width=7)
    table.add_column("URI", style="dim", max_width=35)

    for i, p in enumerate(playlists, 1):
        table.add_row(
            str(i),
            p.get("name", ""),
            p.get("owner", ""),
            str(p.get("total_tracks", 0)),
            p.get("uri", ""),
        )
    console.print(table)


def format_albums(albums: list, title: str = "Albums") -> None:
    """Print a list of album dicts as a rich table."""
    if not albums:
        console.print("[dim]No albums found.[/dim]")
        return

    table = Table(title=title, box=box.SIMPLE)
    table.add_column("#", style="dim", width=4)
    table.add_column("Name", style="bold", max_width=40)
    table.add_column("Artist", style="cyan", max_width=25)
    table.add_column("Year", width=6)
    table.add_column("Tracks", justify="right", width=7)
    table.add_column("URI", style="dim", max_width=35)

    for i, a in enumerate(albums, 1):
        year = a.get("release_date", "")[:4]
        table.add_row(
            str(i),
            a.get("name", ""),
            a.get("artist", ""),
            year,
            str(a.get("total_tracks", 0)),
            a.get("uri", ""),
        )
    console.print(table)


def error(msg: str) -> None:
    """Print an error message to stderr."""
    err_console.print(f"[red]Error:[/red] {msg}")


def success(msg: str) -> None:
    """Print a success message."""
    console.print(f"[green]✓[/green] {msg}")


def info(msg: str) -> None:
    """Print an informational message."""
    console.print(f"[dim]{msg}[/dim]")
