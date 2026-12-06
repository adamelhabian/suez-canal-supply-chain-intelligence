@echo off
C:\msys64\usr\bin\pacman.exe -Sy --noconfirm mingw-w64-x86_64-python-pandas mingw-w64-x86_64-python-psycopg2 mingw-w64-x86_64-python-sqlalchemy mingw-w64-x86_64-python-requests mingw-w64-x86_64-python-dotenv
python 09_Python_ETL\run_pipeline.py
python 09_Python_ETL\export_views_for_bi.py
pause
