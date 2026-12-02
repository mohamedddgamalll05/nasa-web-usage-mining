@echo off
REM Create a virtual environment and install dependencies
python -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt
