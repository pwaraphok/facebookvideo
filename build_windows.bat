@echo off
setlocal

python -m pip install -r requirements.txt -r build-requirements.txt
python -m PyInstaller --noconfirm FacebookVideoDownloader.spec

echo.
echo Build complete: dist\FacebookVideoDownloader.exe
endlocal
