"""Pop2Piano 用のビート検出 (essentia 非依存版)。

transformers の `Pop2PianoFeatureExtractor` はビート検出に essentia の
RhythmExtractor2013 を使うが、essentia は Windows 向け wheel が存在しない。
essentia に依存しているのは `extract_rhythm` メソッドだけなので、
そこだけ librosa のビートトラッカーに差し替えたサブクラスを提供する。
mel スペクトログラム計算やパディング等は HF 実装をそのまま継承する。
"""

import librosa
import numpy as np
from transformers.models.pop2piano.feature_extraction_pop2piano import (
    Pop2PianoFeatureExtractor,
)

# 入力音声はこのサンプリングレートの mono に統一してから渡すこと。
# (extract_rhythm は sr を受け取らないため、呼び出し側との取り決めで固定する)
AUDIO_SR = 44100

FALLBACK_BPM = 120.0


class LibrosaPop2PianoFeatureExtractor(Pop2PianoFeatureExtractor):
    """essentia の代わりに librosa でビート検出する Feature Extractor。

    `manual_bpm` を設定すると、ビート検出を行わず指定テンポの等間隔
    グリッドを使う(ビート検出が上手くいかない曲向けの手動オーバーライド)。
    """

    manual_bpm: float | None = None

    def extract_rhythm(self, audio: np.ndarray):
        sr = AUDIO_SR
        duration = len(audio) / sr

        if self.manual_bpm and self.manual_bpm > 0:
            return self._grid_rhythm(self.manual_bpm, duration)

        tempo, beat_times = librosa.beat.beat_track(y=audio, sr=sr, units="time")
        tempo = float(np.atleast_1d(tempo)[0])
        beat_times = np.asarray(beat_times, dtype=np.float64)

        # ビートがほとんど取れない(静かな曲・極端に短い曲など)場合は
        # 一定テンポのグリッドにフォールバックする
        if beat_times.size < 4 or tempo <= 0:
            return self._grid_rhythm(FALLBACK_BPM, duration)

        confidence = 0.0
        estimates = np.array([])
        beat_intervals = np.diff(beat_times)
        return tempo, beat_times, confidence, estimates, beat_intervals

    @staticmethod
    def _grid_rhythm(bpm: float, duration: float):
        step = 60.0 / bpm
        # interpolate_beat_times が最低 2 点を要求するため 4 拍分は確保する
        beat_times = np.arange(0.0, max(duration, step * 4), step, dtype=np.float64)
        return bpm, beat_times, 0.0, np.array([]), np.diff(beat_times)
