@echo off
title THE TEAM - Console (keep this window open)
cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.grok\bin;%USERPROFILE%\.codex\bin;%LOCALAPPDATA%\Programs\OpenAI\Codex\bin;%LOCALAPPDATA%\Programs\Python\Python313;%LOCALAPPDATA%\Programs\Python\Python313\Scripts;%PATH%"
echo.
echo  Keep this window open while you use THE TEAM. Closing it shuts the console down.
echo.
python console.py
echo.
pause
