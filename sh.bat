@echo off

echo ===============================
echo Starting Project
echo ===============================


start cmd /k "cd /d %~dp0 && python app.py"

timeout /t 5


start http://localhost:5000

timeout /t 2


start cmd /k "ngrok http 5000"

timeout /t 8

start "" "https://api.telegram.org/bot8624162998:AAHjdbInqzwQ78j13I1J3V8eO_VxwsV50BU/setWebhook?url=https://designer-undertone-zombie.ngrok-free.dev/telegram_webhook"

echo ===============================
echo PROJECT READY 🚀
echo ===============================
pause