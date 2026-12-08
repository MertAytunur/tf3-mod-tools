@echo off
title TF3 Banlist Editor
start "" http://127.0.0.1:8733/banlist
python "%~dp0tools\deck_editor.py" --no-browser
pause
