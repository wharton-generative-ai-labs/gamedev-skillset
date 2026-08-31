@echo off
REM Launch the Gemini Video Analyzer GUI. Double-click me.
cd /d "%~dp0"
python gemini_analyzer_gui.py
if errorlevel 1 (
  echo.
  echo The GUI exited with an error. Make sure "python" is on PATH and that
  echo google-genai is installed:  pip install google-genai
  pause
)
