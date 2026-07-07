# 🎹 arange - AIピアノアレンジ生成アプリ

音源を入れるだけで、AI がピアノアレンジ(ピアノカバー)を自動生成する Windows 11 向けローカル Web アプリです。

- **入力**: 音声ファイル (mp3 / wav / m4a など) または **YouTube URL**
- **出力**: ピアノアレンジの **wav** (おまけで MIDI もダウンロード可能)
- **AI**: [Pop2Piano](https://huggingface.co/sweetcocoa/pop2piano) — ポップス音源から直接ピアノカバー MIDI を生成するモデル
- すべて自分の PC 上で動作します(音源が外部サービスに送られることはありません)

## 動作環境

- Windows 11
- Python 3.10〜3.12(**3.13 は非対応**。[python.org](https://www.python.org/downloads/) からインストール。インストーラで "Add python.exe to PATH" にチェック)
- NVIDIA GPU 推奨(なくても CPU で動作しますが、1曲あたり数分〜十数分かかります)
- 空きディスク約 8GB(PyTorch + AI モデル + 音源)

## セットアップ(初回のみ)

1. このリポジトリをダウンロード(`Code > Download ZIP` を展開、または `git clone`)
2. `scripts\setup.bat` をダブルクリック
   - 仮想環境の作成、PyTorch(CUDA 版)、依存ライブラリ、ピアノ音源(SoundFont)のダウンロードが自動で行われます(数分〜十数分)
3. (推奨)動作確認:
   ```bat
   .venv\Scripts\python scripts\selftest.py
   ```
   テスト曲が自動生成され、AI 変換〜音声化まで一通り実行されます。初回は AI モデル約 1GB のダウンロードがあります。

## 使い方

1. `run.bat` をダブルクリック → ブラウザで UI が開きます(http://127.0.0.1:7860)
2. 「📁 音声ファイル」タブで mp3 等をアップロード、または「▶️ YouTube URL」タブに URL を貼り付け
3. **「🎹 ピアノアレンジを生成」** を押す
4. 生成された演奏をその場で再生、wav / MIDI をダウンロード(`output/` フォルダにも保存されます)

### オプション

- **アレンジスタイル**: Pop2Piano が学習した 21 人の演奏スタイルから選べます。曲との相性で仕上がりが大きく変わるので、いくつか試すのがおすすめです。
- **テンポ手動指定 (BPM)**: 自動ビート検出でリズムがずれる場合、曲の BPM を直接指定すると改善することがあります(0 = 自動)。

## 仕組み

```
音声ファイル / YouTube URL
  → yt-dlp で音声取得(URL の場合)
  → ffmpeg で 44.1kHz wav に正規化
  → librosa でビート検出
  → Pop2Piano(AI)がピアノカバー MIDI を生成
  → SoundFont ピアノ音源で wav にレンダリング
```

※ Pop2Piano の標準実装はビート検出に essentia(Windows 非対応)を使いますが、本アプリは librosa による実装に差し替えています(`arrange/beats.py`)。

## トラブルシューティング

| 症状 | 対処 |
|---|---|
| YouTube のダウンロードに失敗する | yt-dlp を更新: `.venv\Scripts\pip install -U yt-dlp` |
| `GPU (CUDA) 利用可否: False` と出る | NVIDIA ドライバを最新に更新して `setup.bat` を再実行。CPU でも動作はします |
| 変換中にメモリ不足(CUDA out of memory) | 他の GPU 使用アプリを閉じる。`arrange/pop2piano_runner.py` の `batch_size` を 8 や 4 に下げる |
| リズムがずれる・テンポがおかしい | オプションの「テンポ手動指定」に曲の BPM を入力 |
| ピアノの音が鳴らない / SoundFont エラー | `assets\GeneralUser-GS.sf2` があるか確認。なければ `setup.bat` を再実行 |
| Python 3.13 しか入っていない | Python 3.12 を追加インストール(複数バージョン共存可)して `setup.bat` を再実行 |

## 注意事項

- YouTube 音源の利用は**私的利用の範囲**にとどめ、YouTube の利用規約および著作権法に従ってください。
- 生成されるアレンジは AI による自動採譜・編曲であり、原曲によって品質は変動します。

## クレジット

- AI モデル: [Pop2Piano](https://github.com/sweetcocoa/pop2piano) (Jongho Choi, Kyogu Lee) / [HuggingFace 実装](https://huggingface.co/sweetcocoa/pop2piano)
- ピアノ音源: [GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS) by S. Christian Collins
