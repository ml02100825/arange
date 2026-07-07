@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
cd /d "%~dp0\.."

echo ============================================
echo  arange セットアップ (初回のみ実行)
echo ============================================
echo.

REM ---- Python 3.10〜3.12 を探す (tinysoundfont が 3.13 に未対応のため) ----
set "PYCMD="
for %%V in (3.12 3.11 3.10) do (
    if not defined PYCMD (
        py -%%V --version >nul 2>nul
        if not errorlevel 1 set "PYCMD=py -%%V"
    )
)
if not defined PYCMD (
    python --version >nul 2>nul
    if not errorlevel 1 (
        echo [警告] Python 3.10〜3.12 が見つからないため、既定の python を使います。
        echo        失敗する場合は https://www.python.org/downloads/ から Python 3.12 を
        echo        インストールしてください (インストール時に "Add to PATH" にチェック)。
        set "PYCMD=python"
    ) else (
        echo [エラー] Python が見つかりません。
        echo https://www.python.org/downloads/ から Python 3.12 をインストールしてください。
        pause
        exit /b 1
    )
)
echo 使用する Python: %PYCMD%

REM ---- 仮想環境 ----
if not exist .venv (
    echo 仮想環境を作成中...
    %PYCMD% -m venv .venv
    if errorlevel 1 ( echo [エラー] venv の作成に失敗しました & pause & exit /b 1 )
)

echo pip を更新中...
.venv\Scripts\python -m pip install --upgrade pip --quiet

echo PyTorch (CUDA版) をインストール中... (数GB・数分かかります)
.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cu126
if errorlevel 1 (
    echo [警告] CUDA 版 PyTorch のインストールに失敗。CPU 版を試します...
    .venv\Scripts\python -m pip install torch
    if errorlevel 1 ( echo [エラー] PyTorch のインストールに失敗しました & pause & exit /b 1 )
)

echo 依存ライブラリをインストール中...
.venv\Scripts\python -m pip install -r requirements.txt
if errorlevel 1 ( echo [エラー] 依存ライブラリのインストールに失敗しました & pause & exit /b 1 )

REM ---- ピアノ音源 (SoundFont) ----
if not exist assets mkdir assets
if not exist assets\GeneralUser-GS.sf2 (
    echo ピアノ音源 ^(SoundFont 約31MB^) をダウンロード中...
    curl.exe -L --fail -o assets\GeneralUser-GS.sf2 "https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/main/GeneralUser-GS.sf2"
    if errorlevel 1 ( echo [エラー] SoundFont のダウンロードに失敗しました & pause & exit /b 1 )
)

echo.
.venv\Scripts\python -c "import torch; print('GPU (CUDA) 利用可否:', torch.cuda.is_available())"
echo.
echo ============================================
echo  セットアップ完了! run.bat でアプリを起動できます。
echo  (初回変換時に AI モデル約1GB のダウンロードがあります)
echo ============================================
pause
