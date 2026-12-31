@echo off
setlocal EnableExtensions EnableDelayedExpansion
title THE TEAM - Setup
cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.grok\bin;%USERPROFILE%\.codex\bin;%LOCALAPPDATA%\Programs\OpenAI\Codex\bin;%LOCALAPPDATA%\Programs\Python\Python313;%LOCALAPPDATA%\Programs\Python\Python313\Scripts;%PATH%"

echo.
echo  ===== THE TEAM setup =====
echo.
echo  This installs Python and the command-line tools for the advisors you choose.
echo  The tools are free downloads, but each one only works with a PAID plan:
echo    ChatGPT (Codex CLI)    - a ChatGPT plan that includes Codex
echo    Claude  (Claude Code)  - a paid Claude plan
echo    Grok    (Grok Build)   - a Grok plan that includes Grok Build
echo  Plans change. Check each company's current plan page before you pay for one.
echo.
echo  For each tool you choose, Setup downloads and runs that company's own
echo  installer script, straight from their site:
echo    https://chatgpt.com/codex/install.ps1
echo    https://claude.ai/install.ps1
echo    https://x.ai/cli/install.ps1
echo  If you'd rather install a tool yourself, answer N and follow the company's
echo  own install page instead.
echo.
choice /c YN /m " Continue"
if errorlevel 2 exit /b

set "R_PY=FAILED" & set "R_CX=SKIPPED" & set "R_CL=SKIPPED" & set "R_GK=SKIPPED"

echo.
echo  [1/4] Python 3.11 or newer
call :pyok
if errorlevel 1 (
  where winget >nul 2>&1
  if errorlevel 1 (
    echo        winget isn't available on this PC. Install Python 3.13 from python.org,
    echo        tick "Add python.exe to PATH" in the installer, then run Setup again.
  ) else (
    echo        Installing Python 3.13...
    winget install -e --id Python.Python.3.13 --scope user --accept-package-agreements --accept-source-agreements
    if errorlevel 1 (
      echo        The Python install did not finish. Check your internet connection and run
      echo        Setup again, or install Python 3.13 from python.org and tick
      echo        "Add python.exe to PATH" in the installer.
      set "R_PY=FAILED"
    ) else (
      call :pyok
      if errorlevel 1 (
        echo        Python is installed, but this window can't see it yet.
        echo        Close this window, then run Setup again.
        set "R_PY=CLOSE AND RERUN"
      ) else ( set "R_PY=READY" )
    )
  )
) else (
  echo        Already installed.
  set "R_PY=READY"
)

echo.
echo  [2/4] ChatGPT advisor (Codex CLI)
call :tool codex "https://chatgpt.com/codex/install.ps1" R_CX
echo.
echo  [3/4] Claude advisor (Claude Code)
call :tool claude "https://claude.ai/install.ps1" R_CL
echo.
echo  [4/4] Grok advisor (Grok Build)
echo        Grok stays switched off in THE TEAM until you turn it on; see the README.
call :tool grok "https://x.ai/cli/install.ps1" R_GK

if not exist "Knowledge\about_me.md" (
  if not exist "Knowledge" mkdir "Knowledge"
  copy /y "about_me_template.md" "Knowledge\about_me.md" >nul
)

echo.
echo  ===== Setup results =====
echo    Python        !R_PY!
echo    ChatGPT       !R_CX!
echo    Claude        !R_CL!
echo    Grok          !R_GK!
echo    Gemini        uses an API key instead (see README, Install step 5)
echo.
echo  Optional: open Knowledge\about_me.md in Notepad and add a little background.
echo  EVERYTHING in that file is sent to every AI company you use, with every
echo  question. Leave out anything you wouldn't send them.
echo.
if not "!R_PY!"=="READY" (
  echo  Python isn't ready yet, so don't run Sign In.bat yet. Fix Python first,
  echo  following the message above, then run Setup again.
) else (
  echo  Next: close this window, then double-click "Sign In.bat".
)
echo.
pause
exit /b

:pyok
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
exit /b %errorlevel%

:tool
where %1 >nul 2>&1
if not errorlevel 1 (
  echo        Already installed.
  set "%3=READY"
  exit /b 0
)
choice /c YN /m "        Install it"
if errorlevel 2 exit /b 0
echo        The installer opens in a separate window. Wait until it says it has finished.
echo        If it then starts the tool by itself, close that window to continue here.
echo        If an installer asks whether to launch its tool now, answer N.
start "Installing %1" /wait powershell -NoProfile -ExecutionPolicy Bypass -Command "try { irm '%~2' | iex } catch { Write-Host $_ -ForegroundColor Red; Read-Host 'The install failed. Press Enter to close this window' }"
where %1 >nul 2>&1
if errorlevel 1 (
  echo        Not found after installing. Close this window and run Setup again;
  echo        if it's still missing, install it from the company's own page.
  set "%3=NOT FOUND"
) else (
  echo        Installed.
  set "%3=READY"
)
exit /b 0
