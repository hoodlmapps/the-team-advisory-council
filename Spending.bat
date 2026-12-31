@echo off
title THE TEAM - Spending
cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.grok\bin;%USERPROFILE%\.codex\bin;%LOCALAPPDATA%\Programs\OpenAI\Codex\bin;%LOCALAPPDATA%\Programs\Python\Python313;%LOCALAPPDATA%\Programs\Python\Python313\Scripts;%PATH%"
python team.py --spend
echo.
pause
