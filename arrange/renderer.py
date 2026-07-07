"""MIDI → wav レンダリング (tinysoundfont + SoundFont)。

外部バイナリ (FluidSynth 等) を必要とせず、pip で入る tinysoundfont で
オフラインレンダリングする。SoundFont (.sf2) は setup スクリプトが
assets/ にダウンロードする。
"""

from pathlib import Path

import numpy as np
import pretty_midi
import soundfile as sf
import tinysoundfont

RENDER_SR = 44100
TAIL_SECONDS = 3.0  # 最終ノートの後の余韻
CHUNK_SAMPLES = RENDER_SR  # 1秒ずつレンダリング

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def find_soundfont() -> Path:
    """assets/ 内の SoundFont (.sf2) を探す。"""
    candidates = sorted(ASSETS_DIR.glob("*.sf2")) if ASSETS_DIR.exists() else []
    if not candidates:
        raise FileNotFoundError(
            f"SoundFont (.sf2) が見つかりません。setup スクリプトを実行するか、"
            f"{ASSETS_DIR} に .sf2 ファイルを置いてください。"
        )
    return candidates[0]


def render_midi_to_wav(midi_path: Path, wav_path: Path, soundfont: Path | None = None) -> Path:
    """MIDI をピアノ音源でレンダリングして 44.1kHz/16bit ステレオ wav に保存する。"""
    midi_path = Path(midi_path)
    soundfont = Path(soundfont) if soundfont else find_soundfont()

    duration = pretty_midi.PrettyMIDI(str(midi_path)).get_end_time() + TAIL_SECONDS

    synth = tinysoundfont.Synth(samplerate=RENDER_SR)
    synth.sfload(str(soundfont))
    seq = tinysoundfont.Sequencer(synth)
    seq.midi_load(str(midi_path))

    total_samples = int(duration * RENDER_SR)
    chunks = []
    rendered = 0
    while rendered < total_samples:
        n = min(CHUNK_SAMPLES, total_samples - rendered)
        buffer = synth.generate(n)  # ステレオ float32 (interleaved)
        chunks.append(np.frombuffer(bytes(buffer), dtype=np.float32).reshape(-1, 2).copy())
        rendered += n

    audio = np.concatenate(chunks, axis=0)

    # ピーク基準で -1dB にノーマライズ (クリッピング防止)
    peak = float(np.max(np.abs(audio)))
    if peak > 0:
        audio = audio * (10 ** (-1.0 / 20) / peak)

    wav_path = Path(wav_path)
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(wav_path), audio, RENDER_SR, subtype="PCM_16")
    return wav_path
