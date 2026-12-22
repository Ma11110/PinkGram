@echo OFF
REM ============================================================================
REM PinkGram - Telegram API keys configuration helper
REM ----------------------------------------------------------------------------
REM This file passes YOUR OWN Telegram API_ID / API_HASH to the build system.
REM
REM HOW TO GET YOUR KEYS:
REM   1. Open https://my.telegram.org and log in with your Telegram account.
REM   2. Open "API development tools".
REM   3. Create an application (any title, for example "PinkGram").
REM   4. Copy "App api_id" (a number) and "App api_hash" (a hex string).
REM
REM Replace the two placeholders below, then run this file from the
REM Telegram\build folder. You may also pass the architecture as the first
REM argument (x64 by default):
REM     pinkgram_api_keys.bat            (x64)
REM     pinkgram_api_keys.bat arm        (ARM64)
REM ============================================================================

set "PINKGRAM_API_ID=PUT_YOUR_API_ID_HERE"
set "PINKGRAM_API_HASH=PUT_YOUR_API_HASH_HERE"

if "%PINKGRAM_API_ID%"=="PUT_YOUR_API_ID_HERE" goto nokeys
if "%PINKGRAM_API_HASH%"=="PUT_YOUR_API_HASH_HERE" goto nokeys

setlocal enabledelayedexpansion
set "FullScriptPath=%~dp0"

set "BUILD_ARCH=%1"
if "%BUILD_ARCH%"=="" set "BUILD_ARCH=x64"

echo [PinkGram] Configuring %BUILD_ARCH% with your own API keys...
python %FullScriptPath%configure.py %BUILD_ARCH% -D TDESKTOP_API_ID=%PINKGRAM_API_ID% -D TDESKTOP_API_HASH=%PINKGRAM_API_HASH%
if %errorlevel% neq 0 goto error

echo.
echo [PinkGram] Configuration finished.
echo [PinkGram] Now open out\Telegram.slnx, select the Telegram project
echo [PinkGram] and build it in Release mode. PinkGram.exe will appear
echo [PinkGram] in the out\Release folder.
echo [PinkGram] Alternative command line build (from the repo root):
echo [PinkGram]   cd out ^&^& cmake --build . --config Release --target Telegram
exit /b 0

:nokeys
echo FAILED: edit this file and put your own api_id / api_hash first.
echo         Get them at https://my.telegram.org - "API development tools".
exit /b 1

:error
echo FAILED: configure.py returned an error.
exit /b 1
