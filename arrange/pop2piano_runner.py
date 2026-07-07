"""Pop2Piano モデルによる「音源 → ピアノアレンジ MIDI」変換。

モデル・トークナイザは初回呼び出し時に 1 回だけロードしてキャッシュする
(初回はモデル約 1GB のダウンロードが発生する)。
CUDA が使えれば GPU、なければ CPU で推論する。
"""

import threading
from pathlib import Path
from typing import Callable, Optional

import librosa
import torch

from .beats import AUDIO_SR, LibrosaPop2PianoFeatureExtractor

MODEL_ID = "sweetcocoa/pop2piano"

# Pop2Piano が学習した 21 種のアレンジスタイル
COMPOSERS = [f"composer{i}" for i in range(1, 22)]
DEFAULT_COMPOSER = "composer1"

_lock = threading.Lock()
_cached = None


def _load_model():
    """モデル・トークナイザ・Feature Extractor を遅延ロードする。"""
    global _cached
    with _lock:
        if _cached is None:
            from transformers import Pop2PianoForConditionalGeneration, Pop2PianoTokenizer

            device = "cuda" if torch.cuda.is_available() else "cpu"
            model = Pop2PianoForConditionalGeneration.from_pretrained(MODEL_ID)
            model.to(device)
            model.eval()
            tokenizer = Pop2PianoTokenizer.from_pretrained(MODEL_ID)
            extractor = LibrosaPop2PianoFeatureExtractor.from_pretrained(MODEL_ID)
            _cached = (model, tokenizer, extractor, device)
    return _cached


def arrange_to_midi(
    wav_path: Path,
    midi_path: Path,
    composer: str = DEFAULT_COMPOSER,
    manual_bpm: Optional[float] = None,
    progress_cb: Optional[Callable[[float, str], None]] = None,
) -> Path:
    """音声ファイルをピアノアレンジ MIDI に変換して保存する。

    Args:
        wav_path: 入力音声 (形式は librosa が読めるものなら何でもよい)
        midi_path: 出力 MIDI の保存先
        composer: アレンジスタイル (composer1〜composer21)
        manual_bpm: 指定するとビート自動検出をスキップして固定テンポを使う
        progress_cb: (0.0-1.0 の進捗, メッセージ) を受け取るコールバック
    """
    if composer not in COMPOSERS:
        raise ValueError(f"composer は {COMPOSERS[0]}〜{COMPOSERS[-1]} から選んでください: {composer}")

    def report(frac: float, msg: str):
        if progress_cb:
            progress_cb(frac, msg)

    report(0.0, "AIモデルを読み込み中...")
    model, tokenizer, extractor, device = _load_model()

    report(0.1, "音声を解析中 (ビート検出)...")
    audio, _ = librosa.load(str(wav_path), sr=AUDIO_SR, mono=True)
    extractor.manual_bpm = manual_bpm
    inputs = extractor(audio=audio, sampling_rate=AUDIO_SR, return_tensors="pt")

    input_features = inputs["input_features"].to(device)
    num_chunks = input_features.shape[0]

    # 2小節ごとのチャンクをミニバッチで推論する (VRAM / RAM 節約)。
    # パディングトークン(0)はデコード時に無視され、各行は自身の EOS で
    # 打ち切られるため、バッチをまたいで連結しても結果は変わらない。
    batch_size = 16 if device == "cuda" else 4
    token_rows = []
    with torch.no_grad():
        for start in range(0, num_chunks, batch_size):
            batch = input_features[start : start + batch_size]
            generated = model.generate(input_features=batch, composer=composer)
            token_rows.append(generated.cpu())
            done = min(start + batch_size, num_chunks)
            report(0.1 + 0.85 * done / num_chunks, f"ピアノアレンジを生成中... ({done}/{num_chunks})")

    pad_id = 0  # Pop2PianoTokenizer の pad_token ("0")
    max_len = max(rows.shape[1] for rows in token_rows)
    tokens = torch.cat(
        [
            torch.nn.functional.pad(rows, (0, max_len - rows.shape[1]), value=pad_id)
            for rows in token_rows
        ],
        dim=0,
    )

    report(0.95, "MIDIに変換中...")
    midi = tokenizer.batch_decode(token_ids=tokens, feature_extractor_output=inputs)[
        "pretty_midi_objects"
    ][0]

    midi_path = Path(midi_path)
    midi_path.parent.mkdir(parents=True, exist_ok=True)
    midi.write(str(midi_path))
    report(1.0, "MIDI生成完了")
    return midi_path
