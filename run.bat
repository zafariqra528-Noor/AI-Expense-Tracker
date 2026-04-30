@echo off
echo ============================================
echo   AI-Powered Expense Tracker
echo ============================================
echo.

REM Check if venv exists
if not exist "venv" (
    echo [ERROR] Virtual environment not found.
    echo Please run setup.bat first.
    pause
    exit /b 1
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Check if dependencies are installed
python -c "import flask" >nul 2>&1
if errorlevel 1 (
    echo [WARNING] Dependencies not installed. Installing now...
    pip install -r requirements.txt
)

REM Create instance directory if needed
if not exist "instance" mkdir instance

REM Run the application
echo Starting AI-Powered Expense Tracker...
echo.
echo ============================================
python app.py