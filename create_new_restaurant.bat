@echo off
echo ========================================
echo   Create New Restaurant Copy
echo ========================================
echo.

set /p NAME="Enter restaurant folder name (e.g. mat3am-elsham): "

echo.
echo Creating copy...
cd ..
xcopy /E /I restaurant-menu-system %NAME%
cd %NAME%

echo.
echo Removing old Git...
rmdir /s /q .git

echo.
echo Initializing new Git...
git init
git add .
git commit -m "first commit - %NAME%"

echo.
echo ========================================
echo   Done! Next steps:
echo ========================================
echo 1. Create new GitHub repo: %NAME%
echo 2. Run: git remote add origin https://github.com/YOUR-USERNAME/%NAME%.git
echo 3. Run: git push -u origin main
echo 4. Deploy on Railway
echo.
pause