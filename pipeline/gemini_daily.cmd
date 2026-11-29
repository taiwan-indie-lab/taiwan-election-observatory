@echo off
cd /d "%~dp0.."
python -I pipeline\gemini_collect.py >> data\inbox\gemini_daily.log 2>&1
