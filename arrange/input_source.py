"""入力処理: mp3 等の音声ファイル / YouTube URL → 44.1kHz wav に正規化。

ffmpeg は imageio-ffmpeg が同梱するバイナリを使うため、別途インストール不要。
"""

import re
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg

AUDIO_SR = 44100

YOUTUBE_URL_RE = re.compile(
    r"^https?://(www\.|m\.|music\.)?(youtube\.com|youtu\.be)/", re.IGNORECASE
)


def is_youtube_url(text: str) -> bool:
    return bool(YOUTUBE_URL_RE.match(text.strip()))


def _sanitize_filename(name: str, max_len: int = 80) -> str:
    name = re.sub(r'[\\/:*?"<>|\r\n]+', "_", name).strip(" ._")
    return name[:max_len] or "audio"


def normalize_to_wav(src_path: Path, dst_path: Path) -> Path:
    """任意の音声/動画ファイルを 44.1kHz ステレオ wav に変換する。"""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    dst_path = Path(dst_path)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg, "-y", "-i", str(src_path),
        "-vn", "-ac", "2", "-ar", str(AUDIO_SR),
        "-f", "wav", str(dst_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg での音声変換に失敗しました:\n{result.stderr[-2000:]}")
    return dst_path


def download_youtube_audio(url: str, work_dir: Path) -> tuple[Path, str]:
    """YouTube から音声をダウンロードし、(音声ファイルパス, 動画タイトル) を返す。"""
    import yt_dlp

    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    options = {
        "format": "bestaudio/best",
        "outtmpl": str(work_dir / "source.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "ffmpeg_location": str(Path(imageio_ffmpeg.get_ffmpeg_exe()).parent),
    }
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
    except yt_dlp.utils.DownloadError as e:
        raise RuntimeError(
            f"YouTube からのダウンロードに失敗しました。URL を確認してください。\n"
            f"(yt-dlp が古い可能性もあります: pip install -U yt-dlp で更新)\n詳細: {e}"
        ) from e

    title = _sanitize_filename(info.get("title") or "youtube_audio")
    downloaded = sorted(work_dir.glob("source.*"))
    if not downloaded:
        raise RuntimeError("YouTube 音声のダウンロード結果が見つかりませんでした。")
    return downloaded[0], title


def resolve_input(
    file_path: str | None = None,
    youtube_url: str | None = None,
    work_dir: Path | None = None,
) -> tuple[Path, str]:
    """入力 (ファイル or YouTube URL) を 44.1kHz wav に解決する。

    Returns:
        (wav のパス, 曲のタイトル)
    """
    work_dir = Path(work_dir) if work_dir else Path(tempfile.mkdtemp(prefix="arange_"))

    if youtube_url and youtube_url.strip():
        url = youtube_url.strip()
        if not is_youtube_url(url):
            raise ValueError("YouTube の URL ではないようです (youtube.com / youtu.be のみ対応)。")
        src, title = download_youtube_audio(url, work_dir)
    elif file_path:
        src = Path(file_path)
        if not src.exists():
            raise FileNotFoundError(f"ファイルが見つかりません: {src}")
        title = _sanitize_filename(src.stem)
    else:
        raise ValueError("音声ファイルか YouTube URL のどちらかを指定してください。")

    wav = normalize_to_wav(src, work_dir / "input_44k.wav")
    return wav, title
