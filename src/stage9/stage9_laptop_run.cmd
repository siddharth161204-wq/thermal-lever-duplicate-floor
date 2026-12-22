@echo off
rem Stage 9: the laptop step that opens the cells' temperatures and currents by window (predictions_stage9.md, pushed
rem before this step). Two codes read the archive in turn, each into its own folder: the study's code (s9_laptop.py and
rem s9_windows.py, with Stage 8's frozen reader and definitions beside it) and the independent recomputation
rem (ind9_laptop.py, with Stage 8's independent reader ind8_laptop.py beside it; it imports nothing of the study's
rem code). Both check the archive's size and SHA-256 and every entry they read against manifest_files.csv, and stop
rem with a line starting STOP before writing anything if one differs. They read straight from the zip, extract
rem nothing, install nothing, and write derived numbers only: no column of the dataset is copied whole.
rem It writes into Downloads\stage9_run: main\, independent\ and two logs. One process at a time, one thread.
setlocal
set "PY=%USERPROFILE%\Downloads\m50_stage5\python\python.exe"
set "ZIP=%USERPROFILE%\Downloads\Full factorial design of experiments dataset for parallel-connected lithium-ion cells imbalanced performance investigation.zip"
set "OUT=%USERPROFILE%\Downloads\stage9_run"
set OMP_NUM_THREADS=1
set OPENBLAS_NUM_THREADS=1
set MKL_NUM_THREADS=1
if not exist "%PY%" (echo Python not found at %PY% & pause & exit /b 1)
if not exist "%ZIP%" (echo Archive not found at %ZIP% & pause & exit /b 1)
for %%F in (s9_laptop.py s9_windows.py s8_read.py s8_test.py a0_structure.py a0_cellnames.py a0_read.py a0_processed.py ind9_laptop.py ind8_laptop.py manifest_files.csv table5_test_matrix.csv calibration.csv) do if not exist "%~dp0%%F" (echo %%F is not beside this file & pause & exit /b 1)
if exist "%OUT%" (echo %OUT% exists already; move it aside first & pause & exit /b 1)
mkdir "%OUT%"
"%PY%" -I "%~dp0s9_laptop.py" --archive "%ZIP%" --manifest "%~dp0manifest_files.csv" --table5 "%~dp0table5_test_matrix.csv" --calibration "%~dp0calibration.csv" --out "%OUT%\main" > "%OUT%\main.log" 2>&1
set "E1=%ERRORLEVEL%"
"%PY%" -I "%~dp0ind9_laptop.py" --archive "%ZIP%" --manifest "%~dp0manifest_files.csv" --table5 "%~dp0table5_test_matrix.csv" --calibration "%~dp0calibration.csv" --out "%OUT%\independent" > "%OUT%\independent.log" 2>&1
set "E2=%ERRORLEVEL%"
echo.
echo s9_laptop.py ended with exit code %E1%, ind9_laptop.py with %E2%. Output and logs in %OUT%
pause
