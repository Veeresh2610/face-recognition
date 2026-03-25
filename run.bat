@echo off
echo Installing Dependencies...
pip install -r requirements.txt
echo Starting ThirdEye Web Server...
set FLASK_APP=app.py
set FLASK_ENV=development
python app.py
pause
