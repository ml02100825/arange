"""入力 → ピアノアレンジ wav までの一連のパイプライン。"""

import re
import tempfile
import time
from pathlib import Path
from typing import Callable, Optional

from .input_source import resolve_input
from .pop2piano_runner import DEFAULT_COMPOSER, arrange_to_midi
from .renderer import render_midi_to_wav

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"


def convert(
    file_path: Optional[str] = None,
    youtube_url: Optional[str] = None,
    composer: str = DEFAULT_COMPOSER,
    manual_bpm: Optional[float] = None,
    progress_cb: Optional[Callable[[float, str], None]] = None,
) -> tuple[Path, Path, str]:
    """音源をピアノアレンジに変換する。

    Returns:
        (wav のパス, MIDI のパス, 曲タイトル)
    """

    def report(frac: float, msg: str):
        if progress_cb:
            progress_cb(frac, msg)

    work_dir = Path(tempfile.mkdtemp(prefix="arange_"))

    report(0.0, "音源を取得中...")
    wav_in, title = resolve_input(file_path=file_path, youtube_url=youtube_url, work_dir=work_dir)

    stamp = time.strftime("%Y%m%d_%H%M%S")
    safe_title = re.sub(r"\s+", "_", title)
    base = OUTPUT_DIR / f"{safe_title}_{stamp}_piano"
    midi_out = base.with_suffix(".mid")
    wav_out = base.with_suffix(".wav")

    # AI 変換は全体進捗の 10%〜90% に割り当てる
    arrange_to_midi(
        wav_in,
        midi_out,
        composer=composer,
        manual_bpm=manual_bpm,
        progress_cb=lambda f, m: report(0.1 + 0.8 * f, m),
    )

    report(0.9, "ピアノ音源で書き出し中...")
    render_midi_to_wav(midi_out, wav_out)
    report(1.0, "完了")
    return wav_out, midi_out, title
