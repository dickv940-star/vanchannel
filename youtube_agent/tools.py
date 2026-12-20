"""Tools yang boleh dipakai agent. Semua mengembalikan data JSON-friendly."""
import json
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from .auth import analytics_service, youtube_service

OUTPUT_DIR = Path("output")
NOTES_FILE = Path("memory/notes.md")


# ---------- BACA DATA ----------
def get_channel_overview():
    res = youtube_service().channels().list(part="snippet,statistics,contentDetails", mine=True).execute()
    if not res.get("items"):
        return {"error": "Channel tidak ditemukan untuk akun yang login."}
    ch = res["items"][0]
    stats = ch["statistics"]
    return {
        "channel_id": ch["id"],
        "title": ch["snippet"]["title"],
        "subscribers": stats.get("subscriberCount"),
        "total_views": stats.get("viewCount"),
        "video_count": stats.get("videoCount"),
        "uploads_playlist": ch["contentDetails"]["relatedPlaylists"]["uploads"],
    }


def list_videos(max_results=10):
    yt = youtube_service()
    overview = get_channel_overview()
    if "error" in overview:
        return overview
    items = yt.playlistItems().list(
        part="contentDetails", playlistId=overview["uploads_playlist"], maxResults=min(int(max_results), 50)
    ).execute().get("items", [])
    ids = [i["contentDetails"]["videoId"] for i in items]
    if not ids:
        return []
    videos = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute()["items"]
    return [
        {
            "video_id": v["id"],
            "title": v["snippet"]["title"],
            "published": v["snippet"]["publishedAt"][:10],
            "duration": v["contentDetails"]["duration"],
            "views": v["statistics"].get("viewCount"),
            "likes": v["statistics"].get("likeCount"),
            "comments": v["statistics"].get("commentCount"),
        }
        for v in videos
    ]


def get_analytics(days=28, group_by="video"):
    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=int(days) - 1)
    query = {
        "ids": "channel==MINE",
        "startDate": start.isoformat(),
        "endDate": end.isoformat(),
        "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,likes,comments",
    }
    if group_by == "video":
        query.update(dimensions="video", sort="-views", maxResults=15)
    elif group_by == "day":
        query.update(dimensions="day", sort="day")
    elif group_by == "traffic_source":
        query.update(metrics="views,estimatedMinutesWatched", dimensions="insightTrafficSourceType", sort="-views")
    else:
        return {"error": "group_by harus video, day, atau traffic_source"}
    res = analytics_service().reports().query(**query).execute()
    cols = [h["name"] for h in res.get("columnHeaders", [])]
    return {"period": f"{start} s/d {end}", "rows": [dict(zip(cols, r)) for r in res.get("rows", [])]}


def keyword_ideas(seed):
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "ds": "yt", "hl": "id", "q": seed}
    )
    with urllib.request.urlopen(url, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8"))
    return {"seed": seed, "suggestions": data[1]}


def list_comments(video_id, max_results=20):
    res = youtube_service().commentThreads().list(
        part="snippet", videoId=video_id, maxResults=min(int(max_results), 100), order="time", textFormat="plainText"
    ).execute()
    out = []
    for item in res.get("items", []):
        top = item["snippet"]["topLevelComment"]["snippet"]
        out.append(
            {
                "comment_id": item["id"],
                "author": top["authorDisplayName"],
                "text": top["textDisplay"],
                "likes": top.get("likeCount", 0),
                "replies": item["snippet"]["totalReplyCount"],
            }
        )
    return out


# ---------- UBAH CHANNEL (butuh persetujuan bos) ----------
def update_video_metadata(video_id, title=None, description=None, tags=None):
    if title is not None and len(title) > 100:
        return {"error": "Judul maksimal 100 karakter."}
    yt = youtube_service()
    found = yt.videos().list(part="snippet", id=video_id).execute().get("items", [])
    if not found:
        return {"error": "Video tidak ditemukan."}
    snippet = found[0]["snippet"]
    if title is not None:
        snippet["title"] = title
    if description is not None:
        snippet["description"] = description
    if tags is not None:
        snippet["tags"] = tags
    yt.videos().update(part="snippet", body={"id": video_id, "snippet": snippet}).execute()
    return {"status": "berhasil", "video_id": video_id}


def reply_to_comment(comment_id, text):
    youtube_service().comments().insert(
        part="snippet", body={"snippet": {"parentId": comment_id, "textOriginal": text}}
    ).execute()
    return {"status": "berhasil", "comment_id": comment_id}


# ---------- OUTPUT & MEMORI ----------
def save_file(filename, content):
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / Path(filename).name  # cegah menulis di luar folder output
    path.write_text(content, encoding="utf-8")
    return {"status": "tersimpan", "path": str(path)}


def save_note(text):
    NOTES_FILE.parent.mkdir(exist_ok=True)
    with NOTES_FILE.open("a", encoding="utf-8") as f:
        f.write(f"- [{date.today()}] {text}\n")
    return {"status": "tercatat"}


def load_notes():
    return NOTES_FILE.read_text(encoding="utf-8") if NOTES_FILE.exists() else ""


# ---------- DAFTAR TOOL UNTUK LLM ----------
def _tool(name, description, properties=None, required=None):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": properties or {}, "required": required or []},
        },
    }


_str = {"type": "string"}
_int = {"type": "integer"}

TOOL_SCHEMAS = [
    _tool("get_channel_overview", "Statistik channel: subscriber, total views, jumlah video."),
    _tool("list_videos", "Daftar video terbaru beserta views, likes, komentar.", {"max_results": _int}),
    _tool(
        "get_analytics",
        "Analitik channel: views, watch time, retensi, subscriber baru. group_by: video, day, atau traffic_source.",
        {"days": _int, "group_by": {"type": "string", "enum": ["video", "day", "traffic_source"]}},
    ),
    _tool("keyword_ideas", "Saran pencarian YouTube (autocomplete) untuk riset kata kunci.", {"seed": _str}, ["seed"]),
    _tool("list_comments", "Komentar terbaru pada sebuah video.", {"video_id": _str, "max_results": _int}, ["video_id"]),
    _tool(
        "update_video_metadata",
        "Ubah judul/deskripsi/tag video. Butuh persetujuan bos.",
        {"video_id": _str, "title": _str, "description": _str, "tags": {"type": "array", "items": _str}},
        ["video_id"],
    ),
    _tool(
        "reply_to_comment",
        "Balas komentar. Butuh persetujuan bos.",
        {"comment_id": _str, "text": _str},
        ["comment_id", "text"],
    ),
    _tool(
        "save_file",
        "Simpan rencana/laporan/naskah ke folder output (mis. rencana-30-hari.md).",
        {"filename": _str, "content": _str},
        ["filename", "content"],
    ),
    _tool("save_note", "Catat pelajaran/keputusan penting agar diingat di sesi berikutnya.", {"text": _str}, ["text"]),
]

HANDLERS = {
    "get_channel_overview": get_channel_overview,
    "list_videos": list_videos,
    "get_analytics": get_analytics,
    "keyword_ideas": keyword_ideas,
    "list_comments": list_comments,
    "update_video_metadata": update_video_metadata,
    "reply_to_comment": reply_to_comment,
    "save_file": save_file,
    "save_note": save_note,
}

WRITE_TOOLS = {"update_video_metadata", "reply_to_comment"}
