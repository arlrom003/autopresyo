@echo off
setlocal
set "MWG_CLI=%~dp0..\.tools\modern-web-guidance\node_modules\.bin\modern-web-guidance.cmd"
if not exist "%MWG_CLI%" (
  echo Modern Web Guidance is missing. Run: npm.cmd install --prefix .tools/modern-web-guidance --no-save modern-web-guidance@latest
  exit /b 1
)
call "%MWG_CLI%" %* --telemetry=false
exit /b %errorlevel%
