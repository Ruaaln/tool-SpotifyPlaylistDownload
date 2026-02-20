import os
import re
import json
import time
import shutil
import urllib.request

from mutagen.mp3 import MP3
from mutagen.id3 import ID3, APIC, error
from mutagen.easyid3 import EasyID3

import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

import yt_dlp

RESET = "\033[0m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
DIM = "\033[2m"

# load_settings
def load_settings():
    try:
        with open("settings.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

# get_spotify_creds
def get_spotify_creds(settings):
    cid = os.environ.get("SPOTIPY_CLIENT_ID")
    csec = os.environ.get("SPOTIPY_CLIENT_SECRET")
    if cid and csec:
        return cid, csec
    try:
        cid = settings["spotify"]["client_id"]
        csec = settings["spotify"]["client_secret"]
        if cid and csec:
            return cid, csec
    except Exception:
        pass
    raise RuntimeError("No client_id/client_secret. Set SPOTIPY_CLIENT_ID & SPOTIPY_CLIENT_SECRET or fill settings.json")

# parse_playlist_id
def parse_playlist_id(s):
    s = (s or "").strip()
    if s.startswith("spotify:playlist:"):
        parts = s.split(":")
        if len(parts) >= 3 and parts[2]:
            return parts[2].split("?", 1)[0].strip()
        raise ValueError("Invalid spotify:playlist: URI")
    if "open.spotify.com/playlist/" in s:
        tail = s.split("open.spotify.com/playlist/", 1)[1]
        pid = tail.split("?", 1)[0].split("/", 1)[0].strip()
        if pid:
            return pid
        raise ValueError("Could not parse playlist id from URL")
    if "?" in s:
        s = s.split("?", 1)[0].strip()
    if 10 <= len(s) <= 80:
        return s
    raise ValueError("Playlist input not recognized")

# safe_name
def safe_name(text):
    text = text or ""
    text = re.sub(r'[\/\\\:\*\?\"\<\>\|]+', "", text)
    text = text.strip()
    return text if text else "unknown"

# ensure_dirs
def ensure_dirs():
    out_dir = os.path.join(os.getcwd(), "output")
    log_dir = os.path.join(os.getcwd(), "logs")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(log_dir, exist_ok=True)
    return out_dir, log_dir

# has_ffmpeg
def has_ffmpeg():
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None

# yt_search_first_video_url
def yt_search_first_video_url(query):
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(f"ytsearch1:{query}", download=False)
        entries = (info or {}).get("entries") or []
        if not entries:
            raise RuntimeError("YouTube search returned no results (blocked/captcha/network).")
        first = entries[0]
        vid = first.get("id")
        if vid:
            return f"https://www.youtube.com/watch?v={vid}"
        url = first.get("url")
        if url and url.startswith("http"):
            return url
        raise RuntimeError("YouTube search result missing id/url.")

# yt_download_to_mp3
def yt_download_to_mp3(video_url, tmp_base):
    if not has_ffmpeg():
        raise RuntimeError("ffmpeg/ffprobe missing. Termux: pkg install ffmpeg")

    outtmpl = tmp_base + ".%(ext)s"
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3"}
        ],
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([video_url])

    mp3_path = tmp_base + ".mp3"
    if os.path.exists(mp3_path):
        return mp3_path
    for name in os.listdir(os.getcwd()):
        if name.startswith(os.path.basename(tmp_base)) and name.lower().endswith(".mp3"):
            return os.path.join(os.getcwd(), name)
    raise RuntimeError("Download finished but no mp3 produced (ffmpeg issue).")

# tag_mp3
def tag_mp3(file_path, tracknumber, title, album, artist, album_art_url):
    audio = MP3(file_path, ID3=ID3)
    try:
        audio.add_tags()
    except error:
        pass

    temp_img = os.path.join(os.getcwd(), "TempAArtImage.jpg")
    urllib.request.urlretrieve(album_art_url, temp_img)

    audio.tags.add(APIC(
        encoding=3,
        mime="image/jpeg",
        type=3,
        desc="cover",
        data=open(temp_img, "rb").read()
    ))
    audio.save()

    try:
        os.remove(temp_img)
    except Exception:
        pass

    e = EasyID3(file_path)
    if tracknumber is not None:
        e["tracknumber"] = str(tracknumber)
    if title:
        e["title"] = str(title)
    if album:
        e["album"] = str(album)
    if artist:
        e["artist"] = str(artist)
    e.save()

# move_to_output
def move_to_output(file_path, out_dir, artist, title):
    base = safe_name(f"{artist} - {title}.mp3")
    target = os.path.join(out_dir, base)
    if not os.path.exists(target):
        os.replace(file_path, target)
        return target
    for i in range(1, 201):
        alt = os.path.join(out_dir, safe_name(f"{artist} - {title} ({i}).mp3"))
        if not os.path.exists(alt):
            os.replace(file_path, alt)
            return alt
    raise RuntimeError("Too many duplicates, cannot move file.")

# append_line
def append_line(path, line):
    with open(path, "a", encoding="utf-8") as f:
        f.write(line.rstrip("\n") + "\n")

# fetch_playlist_tracks
def fetch_playlist_tracks(sp, playlist_id):
    tracks = []
    offset = 0
    while True:
        res = sp.playlist_items(
            playlist_id,
            offset=offset,
            additional_types=("track",),
        )
        items = (res or {}).get("items") or []
        if not items:
            break
        tracks.extend(items)
        if (res or {}).get("next") is None:
            break
        offset += len(items)
    return tracks

settings = load_settings()
out_dir, log_dir = ensure_dirs()

success_log = os.path.join(log_dir, "success.txt")
fail_log = os.path.join(log_dir, "failed.txt")
json_log = os.path.join(log_dir, "run.jsonl")

print("[Top Level] Importing third party libraries")
print("[Top Level] Setting up Spotify object...")

client_id, client_secret = get_spotify_creds(settings)
sp = spotipy.Spotify(client_credentials_manager=SpotifyClientCredentials(client_id=client_id, client_secret=client_secret))
sp.trace = False

uri = input("[Top Level] Enter uri: ").strip()
playlist_id = parse_playlist_id(uri)

start = time.time()
items = fetch_playlist_tracks(sp, playlist_id)

print(f"{CYAN}Tracks found:{RESET} {len(items)}")
if not has_ffmpeg():
    print(f"{YELLOW}WARN:{RESET} ffmpeg/ffprobe missing -> MP3 convert will fail. Run: pkg install ffmpeg")

ok = 0
bad = 0

for idx, item in enumerate(items, start=1):
    track = (item or {}).get("track") or {}
    if not track:
        continue
    if track.get("is_local"):
        continue

    try:
        artist = ((track.get("artists") or [{}])[0].get("name")) or ""
        title = track.get("name") or ""
        album = ((track.get("album") or {}).get("name")) or ""
        images = ((track.get("album") or {}).get("images")) or []
        album_art = images[0].get("url") if images else ""
        track_no = track.get("track_number")

        if not artist or not title:
            raise RuntimeError("Missing artist/title from Spotify.")
        if not album_art:
            raise RuntimeError("Missing album art from Spotify.")

        query = f"{artist} {title}"
        print(f"{DIM}{idx:03d}/{len(items):03d}{RESET} {CYAN}Searching:{RESET} {query}")

        video_url = yt_search_first_video_url(query)
        print(f"{DIM}     {RESET}{CYAN}Video:{RESET} {video_url}")

        tmp_base = os.path.join(os.getcwd(), "download_temp")
        for ext in (".mp3", ".m4a", ".webm", ".opus", ".part"):
            p = tmp_base + ext
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass

        mp3_path = yt_download_to_mp3(video_url, tmp_base)
        tag_mp3(mp3_path, track_no, title, album, artist, album_art)
        saved = move_to_output(mp3_path, out_dir, artist, title)

        ok += 1
        line = f"[OK] {artist} - {title} -> {saved}"
        print(f"{GREEN}{line}{RESET}")
        append_line(success_log, line)
        append_line(json_log, json.dumps({"status": "ok", "artist": artist, "title": title, "video": video_url, "file": saved}, ensure_ascii=False))

    except Exception as e:
        bad += 1
        err = str(e)
        line = f"[FAIL] {artist} - {title} :: {err}"
        print(f"{RED}{line}{RESET}")
        append_line(fail_log, line)
        append_line(json_log, json.dumps({"status": "fail", "artist": artist, "title": title, "error": err}, ensure_ascii=False))
        continue

elapsed = int(time.time() - start)
print(f"{CYAN}Done.{RESET} ok={ok} fail={bad} time={elapsed}s")
print(f"{CYAN}Logs:{RESET} {log_dir}")
input("Complete")