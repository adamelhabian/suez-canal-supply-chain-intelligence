@echo off
cd /d D:\Suez_Canal_Intelligence
set "FOUND_PY="
for /f "delims=" %%p in ('where /r C:\ python.exe 2^>nul ^| findstr /v /i "msys64"') do if not defined FOUND_PY set "FOUND_PY=%%p"
if not defined FOUND_PY for /f "delims=" %%p in ('where /r D:\ python.exe 2^>nul') do if not defined FOUND_PY set "FOUND_PY=%%p"
if defined FOUND_PY (
  echo Found Python: "%FOUND_PY%"
  if not exist .venv "%FOUND_PY%" -m venv .venv
  call .venv\Scripts\activate.bat
  python -m pip install --upgrade pip
  pip install pandas psycopg2-binary sqlalchemy requests python-dotenv
  python 09_Python_ETL\run_pipeline.py
  python 09_Python_ETL\export_views_for_bi.py
 ) else if exist C:\msys64\usr\bin\pacman.exe (
  echo Installing via MSYS64 pacman...
  C:\msys64\usr\bin\pacman.exe -Sy --noconfirm mingw-w64-x86_64-python-pandas mingw-w64-x86_64-python-psycopg2 mingw-w64-x86_64-python-sqlalchemy mingw-w64-x86_64-python-requests mingw-w64-x86_64-python-dotenv
  python 09_Python_ETL\run_pipeline.py
  python 09_Python_ETL\export_views_for_bi.py
 ) else (
  echo No Python installation with pip or pacman found.
  exit /b 1
)
