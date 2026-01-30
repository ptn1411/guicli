@echo off
REM Build script for guicli on Windows
REM Alternative to Makefile for Windows users
REM
REM Usage:
REM   build.bat help
REM   build.bat build-win
REM   build.bat build-no-web
REM   build.bat clean
REM   build.bat test
REM
REM Requirements: 12.1, 12.5, 12.6, 12.7

setlocal enabledelayedexpansion

if "%1"=="" goto help
if "%1"=="help" goto help
if "%1"=="clean" goto clean
if "%1"=="build-win" goto build_win
if "%1"=="build-no-web" goto build_no_web
if "%1"=="test" goto test
if "%1"=="install-deps" goto install_deps

echo Unknown command: %1
goto help

:help
echo guicli Build System for Windows
echo ================================
echo.
echo Available commands:
echo   build.bat build-win      - Build Windows binary with Playwright
echo   build.bat build-no-web   - Build lightweight binary without Playwright
echo   build.bat clean          - Remove build artifacts
echo   build.bat test           - Test the built binary
echo   build.bat install-deps   - Install Python dependencies
echo   build.bat help           - Show this help
echo.
goto end

:clean
echo Cleaning build artifacts...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
echo Clean complete.
goto end

:install_deps
echo Installing Python dependencies...
python -m pip install --upgrade pip
python -m pip install -e .
python -m pip install pyinstaller
echo Dependencies installed.
goto end

:build_win
echo Building guicli for Windows...
echo Platform: Windows
echo Spec file: guicli.spec
echo.

echo Step 1: Cleaning previous builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo Step 2: Running PyInstaller...
python -m PyInstaller guicli.spec --clean --noconfirm
if errorlevel 1 (
    echo ERROR: PyInstaller failed
    exit /b 1
)

echo Step 3: Installing Playwright Chromium...
python -m playwright install chromium

echo Step 4: Copying Playwright browsers to dist...
if exist "%USERPROFILE%\AppData\Local\ms-playwright" (
    xcopy /E /I /Y "%USERPROFILE%\AppData\Local\ms-playwright" "dist\ms-playwright"
)

echo.
echo Build complete!
echo Binary location: dist\guicli.exe
echo Binary size: ~150-200MB (with Chromium)
echo.
echo To test the build:
echo   dist\guicli.exe --help
echo   build.bat test
echo.
goto end

:build_no_web
echo Building guicli (no-web) - Lightweight version...
echo Platform: Windows
echo Spec file: guicli-noweb.spec
echo.
echo This build EXCLUDES:
echo   - Playwright web automation
echo   - Chromium browser bundle
echo.

echo Step 1: Cleaning previous builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo Step 2: Running PyInstaller...
python -m PyInstaller guicli-noweb.spec --clean --noconfirm
if errorlevel 1 (
    echo ERROR: PyInstaller failed
    exit /b 1
)

echo.
echo Build complete!
echo Binary location: dist\guicli-noweb.exe
echo Binary size: ~40-50MB (without Chromium)
echo.
echo To test the build:
echo   dist\guicli-noweb.exe --help
echo   build.bat test
echo.
echo LIMITATIONS:
echo   - Web automation commands will NOT work
echo   - Use only for desktop automation workflows
echo.
goto end

:test
echo Testing guicli build...
if exist dist\guicli.exe (
    python test_build.py --binary dist\guicli.exe
) else if exist dist\guicli-noweb.exe (
    python test_build.py --binary dist\guicli-noweb.exe --no-web
) else (
    echo ERROR: No binary found in dist directory
    echo Run 'build.bat build-win' or 'build.bat build-no-web' first
    exit /b 1
)
goto end

:end
endlocal
