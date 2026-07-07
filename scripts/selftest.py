"""セットアップ後の自己診断スクリプト。

合成した短いテスト曲を実際に AI パイプラインに通して、
環境が正しく動くこと (モデルDL・GPU・音声化まで) を確認する。

使い方 (リポジトリ直下で):
    .venv\\Scripts\\python scripts\\selftest.py
"""

import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import soundfile as sf


def synthesize_test_song(path: Path, duration: float = 20.0, sr: int = 44100):
    """120bpm のコード進行 + パルスの簡単なテスト曲を合成する。"""
    t = np.arange(int(sr * duration)) / sr
    audio = np.zeros_like(t)
    chords = [
        (261.63, 329.63, 392.0),   # C
        (220.0, 261.63, 329.63),   # Am
        (174.61, 220.0, 261.63),   # F
        (196.0, 246.94, 293.66),   # G
    ]
    beat = 0.5  # 120bpm
    for i in range(int(duration / beat)):
        s = int(i * beat * sr)
        e = int(min((i + 1) * beat, duration) * sr)
        seg = t[s:e] - t[s]
        env = np.exp(-seg * 3.0)
        for f in chords[(i // 4) % len(chords)]:
            audio[s:e] += 0.2 * env * np.sin(2 * np.pi * f * seg)
        audio[s:e] += 0.3 * np.exp(-seg * 40.0) * np.sin(2 * np.pi * 1000 * seg)
    audio /= np.max(np.abs(audio)) * 1.2
    sf.write(str(path), audio, sr)


def main():
    import torch

    print(f"Python: {sys.version.split()[0]}")
    print(f"GPU (CUDA): {'利用可能: ' + torch.cuda.get_device_name(0) if torch.cuda.is_available() else '利用不可 (CPUで実行します)'}")
    print()

    work = Path(tempfile.mkdtemp(prefix="arange_selftest_"))
    song = work / "test_song.wav"
    print("1/2 テスト曲を合成中...")
    synthesize_test_song(song)

    print("2/2 ピアノアレンジに変換中... (初回はモデル約1GBのダウンロードがあります)")
    t0 = time.time()
    from arrange.pipeline import convert

    wav_out, midi_out, _ = convert(
        file_path=str(song),
        progress_cb=lambda frac, msg: print(f"   [{frac * 100:3.0f}%] {msg}"),
    )
    elapsed = time.time() - t0

    data, _ = sf.read(str(wav_out))
    peak = float(np.max(np.abs(data)))
    assert peak > 0.01, "出力音声が無音です"

    print()
    print(f"✅ 自己診断 OK ({elapsed:.0f}秒)")
    print(f"   wav : {wav_out}")
    print(f"   MIDI: {midi_out}")
    print("   上記の wav を再生して、ピアノの音が鳴ることを確認してください。")


if __name__ == "__main__":
    main()
