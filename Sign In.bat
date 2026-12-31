@echo off
setlocal EnableExtensions
title THE TEAM - Sign in
cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.grok\bin;%USERPROFILE%\.codex\bin;%LOCALAPPDATA%\Programs\OpenAI\Codex\bin;%LOCALAPPDATA%\Programs\Python\Python313;%LOCALAPPDATA%\Programs\Python\Python313\Scripts;%PATH%"

echo.
echo  ===== Sign in, one time =====
echo  Each sign-in opens your browser. Sign in, then come back to this window.
echo  Answer N for any advisor you don't have a plan for.
echo.

where codex >nul 2>&1
if not errorlevel 1 (
  choice /c YN /m " ChatGPT: sign in now? Choose 'Sign in with ChatGPT', not an API key"
  if not errorlevel 2 call codex login
)
echo.
where claude >nul 2>&1
if not errorlevel 1 (
  choice /c YN /m " Claude: sign in now? Use your Claude account, not Console or an API key"
  if not errorlevel 2 call claude auth login
)
echo.
where grok >nul 2>&1
if not errorlevel 1 (
  choice /c YN /m " Grok: sign in now? Use the account with your Grok plan"
  if not errorlevel 2 call grok login
)

echo.
if defined GEMINI_API_KEY (
  echo  Gemini key found.
) else (
  echo  No Gemini key in this window. That's fine if you're skipping Gemini and the
  echo  Researcher. If you just added the key, close this window and run Sign In again.
)

echo.
echo  ===== Checking the Team =====
python team.py --check
echo.
echo  Advisors you skipped will show as not set up. That's expected.
echo  When the ones you chose say [ok] or [safe], double-click "Team Console.bat".
pause
