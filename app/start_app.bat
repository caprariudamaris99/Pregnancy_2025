@echo off
echo Activare mediu virtual...
call venv\Scripts\activate.bat

echo Setare variabile de mediu...
set FLASK_APP=run.py
set FLASK_ENV=development

echo Pornire aplicație Flask...
flask run

pause
