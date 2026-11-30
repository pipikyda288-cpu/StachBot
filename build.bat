@echo off
cd /d "%~dp0"
py -3 -m pip install -r requirements.txt pyinstaller || goto error
py -3 -m unittest discover -v || goto error
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name StashAssistant --collect-submodules pynput main.py || goto error
echo Done: dist\StashAssistant.exe
pause
exit /b 0
:error
echo Build failed.
pause
exit /b 1
