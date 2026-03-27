@echo off
title Smart Timetable Generator - Setup & Run
color 0A

echo ============================================
echo   Smart Timetable Generator (AI Based)
echo   Setup Script
echo ============================================
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found! Install Python 3.8+ from python.org
    pause
    exit /b 1
)

echo [1/4] Python found!

REM Install requirements
echo [2/4] Installing Python dependencies...
cd backend
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)

echo [3/4] Dependencies installed!

REM Check MySQL
echo [4/4] NOTE: Make sure MySQL/XAMPP is running!
echo.
echo ============================================
echo   NEXT STEPS:
echo   1. Start XAMPP (Apache + MySQL)
echo   2. Open phpMyAdmin - http://localhost/phpmyadmin
echo   3. Run: database\schema.sql
echo   4. Then run: run_backend.bat
echo ============================================
echo.
pause
