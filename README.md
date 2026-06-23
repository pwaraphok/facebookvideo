# Facebook Video Downloader

Simple Windows GUI app to download Facebook videos as MP4 (uses yt-dlp).

## Windows EXE

Download the latest build:

https://github.com/pwaraphok/facebookvideo/releases/tag/windows-latest

Double-click `FacebookVideoDownloader.exe`. No Python install required.

Optional: install [ffmpeg](https://ffmpeg.org/download.html) and add it to your PATH for best MP4 quality (video + audio merge).

## Build on Windows

```bat
build_windows.bat
```

Output: `dist\FacebookVideoDownloader.exe`

## Run from source

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
