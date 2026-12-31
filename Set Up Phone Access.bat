@echo off
setlocal EnableExtensions
title THE TEAM - Phone access setup

rem Tailscale Serve needs an Administrator window on Windows
net session >nul 2>&1
if errorlevel 1 (
  echo Asking Windows for administrator permission...
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)

cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.grok\bin;%USERPROFILE%\.codex\bin;%LOCALAPPDATA%\Programs\OpenAI\Codex\bin;%LOCALAPPDATA%\Programs\Python\Python313;%PATH%"
set "TS=%ProgramFiles%\Tailscale\tailscale.exe"
if not exist "%TS%" for /f "delims=" %%i in ('where tailscale 2^>nul') do set "TS=%%i"
if not exist "%TS%" (
  echo.
  echo  Tailscale isn't installed on this PC yet. Install it from tailscale.com,
  echo  sign in, then run this again.
  pause
  exit /b
)

echo.
echo  ===== Phone access for THE TEAM =====
echo.
echo  [1/4] Checking Tailscale is signed in...
"%TS%" status >nul 2>&1
if errorlevel 1 (
  echo        Tailscale isn't connected. Open Tailscale, sign in, then run this again.
  pause
  exit /b
)
echo        Connected.

echo.
echo  [2/4] Set the PIN your phone will use.
python console.py --set-pin

echo.
echo  [3/4] Sharing the console privately with your own Tailscale devices...
echo        If a browser page asks to enable HTTPS for your tailnet, approve it,
echo        then come back here.
"%TS%" serve --bg localhost:8777
echo.
"%TS%" serve status
echo.
echo        The https://...ts.net address above is the one to open on your phone.

echo.
echo  [4/4] Optional settings
choice /c YN /m "        Keep this PC awake while plugged in (so the phone can always reach it)"
if not errorlevel 2 (
  powercfg /change standby-timeout-ac 0
  powercfg /change hibernate-timeout-ac 0
  echo        Done. Sleep on battery is unchanged. Closing the lid may still sleep it;
  echo        that's under Settings ^> System ^> Power ^> Lid controls.
)
choice /c YN /m "        Start THE TEAM automatically when Windows starts"
if not errorlevel 2 (
  set "SU=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\THE TEAM background.bat"
  > "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\THE TEAM background.bat" (
    echo @echo off
    echo cd /d "%~dp0"
    echo set "PATH=%%USERPROFILE%%\.grok\bin;%%USERPROFILE%%\.local\bin;%%PATH%%"
    echo start "THE TEAM" /min python console.py --no-browser
  )
  echo        Done. It will start minimized at sign-in.
)

echo.
echo  ===== Finished =====
echo  On your phone: open Chrome, go to the https://...ts.net address shown above,
echo  enter your PIN, then menu (three dots) ^> Add to Home screen ^> Install.
echo.
pause
