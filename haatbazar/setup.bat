@echo off
cd /d %~dp0
python -m venv venv || goto :err
call venv\Scripts\activate.bat
pip install -r requirements.txt || goto :err
python manage.py makemigrations shop || goto :err
python manage.py migrate || goto :err
python manage.py createsuperuser
python manage.py runserver
:err
pause
