@echo off
echo ============================================
echo   AI-Powered Expense Tracker - Setup
echo ============================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

echo [OK] Python detected:
python --version
echo.

REM Create virtual environment
echo [1/5] Creating virtual environment...
if exist "venv" (
    echo      Virtual environment already exists. Skipping...
) else (
    python -m venv venv
    echo      Virtual environment created successfully.
)
echo.

REM Activate virtual environment
echo [2/5] Activating virtual environment...
call venv\Scripts\activate.bat
echo      Virtual environment activated.
echo.

REM Upgrade pip
echo [3/5] Upgrading pip...
python -m pip install --upgrade pip
echo.

REM Install dependencies
echo [4/5] Installing dependencies from requirements.txt...
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)
echo      Dependencies installed successfully.
echo.

REM Create instance directory
echo [5/5] Setting up directories...
if not exist "instance" mkdir instance
echo      Directories ready.
echo.

REM Create .env file if it doesn't exist
if not exist ".env" (
    echo Creating .env file from template...
    copy .env.example .env
    echo      .env file created. You can customize it if needed.
)

echo ============================================
echo   Setup Complete!
echo ============================================
echo.
echo To run the application:
echo   1. Run: run.bat
echo   OR
echo   2. Run: venv\Scripts\activate.bat ^&^& python app.py
echo.
echo The app will be available at: http://127.0.0.1:5000
echo.
pause