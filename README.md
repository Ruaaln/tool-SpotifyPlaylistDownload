# Spotify Playlist Downloader

![Banner](image/baner.png)

Spotify playlist linkini verirsən, script playlistdəki mahnıları tapır, YouTube-da axtarıb audionu endirir, MP3-ə çevirir və ID3 tag-ları (artist, title, album, cover) əlavə edib `output/` qovluğuna saxlayır.

---

## Xüsusiyyətlər
- Playlist linki/ID/URI qəbul edir
- YouTube axtarış + download
- MP3 konvert + cover şəkli + ID3 tag
- Log sistemi (success / fail)

---

## Tələblər
- Python 3.10+
- ffmpeg (MP3 konvert üçün)

---

## Quraşdırma

### 1. Repo klonla
```bash
git clone https://github.com/Ruaaln/spotify-playlist-downloader
cd spotify-playlist-downloader
```

### 2. Paketləri qur
```bash
pip install -r requirements.txt
pip install -U yt-dlp
```

### 3. ffmpeg qur (Termux)
```bash
pkg install ffmpeg
```

---

## Spotify API açarları

Spotify API lazımdır.

👉 https://developer.spotify.com/dashboard

1. Create App
2. Client ID və Secret götür

### ENV ilə (tövsiyə olunur)
```bash
export SPOTIPY_CLIENT_ID="YOUR_ID"
export SPOTIPY_CLIENT_SECRET="YOUR_SECRET"
```

Kalıcı etmək:
```bash
echo 'export SPOTIPY_CLIENT_ID="YOUR_ID"' >> ~/.bashrc
echo 'export SPOTIPY_CLIENT_SECRET="YOUR_SECRET"' >> ~/.bashrc
source ~/.bashrc
```

---

## İşlətmə

```bash
python Spotify_P_D.py
```

Playlist linkini yapışdır:
```
https://open.spotify.com/playlist/61VKiTTx1zpTzooYxdu8ZD
```

Script özü ID-ni çıxarır və işləyir.

---

## Çıxış

- `output/` → MP3 fayllar
- `logs/success.txt` → uğurlu mahnılar
- `logs/failed.txt` → xətalı mahnılar
- `logs/run.jsonl` → debug log

---

## Tipik xətalar

### invalid_client
Spotify API səhvdir
- ID/Secret yenidən yoxla
- Secret copy edərkən boşluq düşməsin

### ffmpeg not found
```bash
pkg install ffmpeg
```

---

## Author
**Ruaaln**  
https://github.com/Ruaaln
