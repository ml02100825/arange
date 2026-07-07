"""arange - 音源をピアノアレンジに変換するローカルWebアプリ。

起動するとブラウザで UI が開く。mp3 等の音声ファイル、または YouTube URL を
入力すると、AI (Pop2Piano) がピアノアレンジを生成し wav で出力する。
"""

import traceback

import gradio as gr

from arrange.pipeline import convert
from arrange.pop2piano_runner import COMPOSERS, DEFAULT_COMPOSER

STYLE_CHOICES = [(f"スタイル {i + 1} ({c})", c) for i, c in enumerate(COMPOSERS)]


def run_convert(audio_file, youtube_url, composer, manual_bpm, progress=gr.Progress()):
    if not audio_file and not (youtube_url and youtube_url.strip()):
        raise gr.Error("音声ファイルをアップロードするか、YouTube URL を入力してください。")

    bpm = float(manual_bpm) if manual_bpm and manual_bpm > 0 else None
    try:
        wav_path, midi_path, title = convert(
            file_path=audio_file,
            youtube_url=youtube_url,
            composer=composer,
            manual_bpm=bpm,
            progress_cb=lambda frac, msg: progress(frac, desc=msg),
        )
    except (ValueError, FileNotFoundError, RuntimeError) as e:
        raise gr.Error(str(e))
    except Exception as e:
        traceback.print_exc()
        raise gr.Error(f"変換中に予期しないエラーが発生しました: {e}")

    return (
        gr.update(value=str(wav_path), label=f"🎹 {title} (ピアノアレンジ)"),
        str(wav_path),
        str(midi_path),
    )


with gr.Blocks(title="arange - AIピアノアレンジ") as demo:
    gr.Markdown(
        """
        # 🎹 arange - AIピアノアレンジ
        音源を入れるだけで、AIがピアノアレンジ(ピアノカバー)を生成します。

        1. **音声ファイル**をアップロード、または **YouTube URL** を入力
        2. 「ピアノアレンジを生成」を押す(初回はAIモデルのダウンロードで数分かかります)
        3. 生成された演奏を再生・ダウンロード
        """
    )

    with gr.Tabs():
        with gr.Tab("📁 音声ファイル"):
            audio_file = gr.Audio(
                label="音声ファイル (mp3 / wav / m4a など)",
                type="filepath",
                sources=["upload"],
            )
        with gr.Tab("▶️ YouTube URL"):
            youtube_url = gr.Textbox(
                label="YouTube の URL",
                placeholder="https://www.youtube.com/watch?v=...",
            )

    with gr.Accordion("オプション", open=False):
        composer = gr.Dropdown(
            choices=STYLE_CHOICES,
            value=DEFAULT_COMPOSER,
            label="アレンジスタイル",
            info="Pop2Piano が学習した21人の演奏スタイル。曲との相性で仕上がりが変わります。",
        )
        manual_bpm = gr.Number(
            value=0,
            label="テンポ手動指定 (BPM)",
            info="0 = 自動検出。自動検出でリズムがずれる場合に曲のBPMを直接指定してください。",
        )

    convert_btn = gr.Button("🎹 ピアノアレンジを生成", variant="primary", size="lg")

    result_audio = gr.Audio(label="ピアノアレンジ", type="filepath", interactive=False)
    with gr.Row():
        wav_file = gr.File(label="wav をダウンロード")
        midi_file = gr.File(label="MIDI をダウンロード (おまけ)")

    convert_btn.click(
        fn=run_convert,
        inputs=[audio_file, youtube_url, composer, manual_bpm],
        outputs=[result_audio, wav_file, midi_file],
    )

    gr.Markdown(
        "⚠️ YouTube 音源の利用は私的利用の範囲にとどめ、各サービスの利用規約に従ってください。"
    )


if __name__ == "__main__":
    demo.queue().launch(inbrowser=True, server_name="127.0.0.1", server_port=7860)
