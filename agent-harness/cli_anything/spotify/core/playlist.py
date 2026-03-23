"""
Playlist and library management via the Spotify Web API.
"""

from cli_anything.spotify.core.auth import get_client
from cli_anything.spotify.core import applescript as _as


def _playlist_dict(item: dict) -> dict:
    return {
        "id": item["id"],
        "uri": item["uri"],
        "name": item["name"],
        "owner": item.get("owner", {}).get("display_name", ""),
        "total_tracks": item.get("tracks", {}).get("total", 0),
        "public": item.get("public"),
        "collaborative": item.get("collaborative", False),
        "description": item.get("description", ""),
    }


def _track_dict(item: dict) -> dict:
    """Map a playlist item wrapper to a track dict. Returns {} for null/local tracks."""
    track = item.get("track")
    if not track or not track.get("id"):
        return {}
    return {
        "id": track.get("id", ""),
        "uri": track.get("uri", ""),
        "name": track.get("name", ""),
        "artist": ", ".join(a["name"] for a in track.get("artists", [])),
        "album": track.get("album", {}).get("name", ""),
        "duration_ms": track.get("duration_ms", 0),
        "added_at": item.get("added_at", ""),
    }


def get_user_playlists(limit: int = 50) -> list:
    """List the current user's playlists."""
    sp = get_client()
    results = sp.current_user_playlists(limit=limit)
    return [_playlist_dict(p) for p in results.get("items", [])]


def get_playlist(playlist_id: str, tracks_limit: int = 50) -> dict:
    """Get playlist details with tracks."""
    sp = get_client()
    pl = sp.playlist(playlist_id)
    # Reuse the first page of tracks already in the playlist() response
    tracks_page = pl.get("tracks", {})
    items = tracks_page.get("items", [])
    # Only fetch more if needed and more exist
    if tracks_limit > len(items) and tracks_page.get("next"):
        tracks_raw = sp.playlist_items(playlist_id, limit=min(tracks_limit, 100))
        items = tracks_raw.get("items", [])
    items = items[:tracks_limit]
    tracks = [t for t in (_track_dict(i) for i in items) if t]
    return {
        **_playlist_dict(pl),
        "tracks": tracks,
    }


def create_playlist(name: str, description: str = "", public: bool = False) -> dict:
    """Create a new playlist for the current user."""
    sp = get_client()
    me = sp.current_user()
    pl = sp.user_playlist_create(
        me["id"], name, public=public, description=description
    )
    return _playlist_dict(pl)


def add_tracks_to_playlist(playlist_id: str, track_uris: list) -> dict:
    """Add tracks to a playlist."""
    sp = get_client()
    sp.playlist_add_items(playlist_id, track_uris)
    return {"action": "add_tracks", "playlist_id": playlist_id, "count": len(track_uris)}


def remove_tracks_from_playlist(playlist_id: str, track_uris: list) -> dict:
    """Remove tracks from a playlist."""
    sp = get_client()
    sp.playlist_remove_all_occurrences_of_items(playlist_id, track_uris)
    return {"action": "remove_tracks", "playlist_id": playlist_id, "count": len(track_uris)}


def play_playlist(uri: str) -> dict:
    """Play a playlist URI via AppleScript (local app)."""
    _as.play_uri(uri)
    return {"action": "play_playlist", "uri": uri}


def get_liked_songs(limit: int = 50, offset: int = 0) -> list:
    """Get the user's liked/saved tracks."""
    sp = get_client()
    results = sp.current_user_saved_tracks(limit=limit, offset=offset)
    return [_track_dict(t) for t in results.get("items", []) if t.get("track")]


def like_track(track_id: str) -> dict:
    """Save (like) a track."""
    sp = get_client()
    sp.current_user_saved_tracks_add([track_id])
    return {"action": "like", "track_id": track_id}


def unlike_track(track_id: str) -> dict:
    """Remove (unlike) a saved track."""
    sp = get_client()
    sp.current_user_saved_tracks_delete([track_id])
    return {"action": "unlike", "track_id": track_id}


def is_track_liked(track_id: str) -> bool:
    """Check if a track is in the user's library."""
    sp = get_client()
    results = sp.current_user_saved_tracks_contains([track_id])
    return bool(results and results[0])


def get_recently_played(limit: int = 20) -> list:
    """Get recently played tracks."""
    sp = get_client()
    results = sp.current_user_recently_played(limit=limit)
    items = []
    for item in results.get("items", []):
        track = item.get("track", {})
        items.append({
            "id": track.get("id", ""),
            "uri": track.get("uri", ""),
            "name": track.get("name", ""),
            "artist": ", ".join(a["name"] for a in track.get("artists", [])),
            "album": track.get("album", {}).get("name", ""),
            "played_at": item.get("played_at", ""),
        })
    return items


def get_top_tracks(time_range: str = "medium_term", limit: int = 20) -> list:
    """
    Get user's top tracks.
    time_range: short_term (4 weeks), medium_term (6 months), long_term (all time)
    """
    sp = get_client()
    results = sp.current_user_top_tracks(time_range=time_range, limit=limit)
    from cli_anything.spotify.core.search import _track_dict
    return [_track_dict(t) for t in results.get("items", [])]


def get_top_artists(time_range: str = "medium_term", limit: int = 20) -> list:
    """Get user's top artists."""
    sp = get_client()
    results = sp.current_user_top_artists(time_range=time_range, limit=limit)
    from cli_anything.spotify.core.search import _artist_dict
    return [_artist_dict(a) for a in results.get("items", [])]
