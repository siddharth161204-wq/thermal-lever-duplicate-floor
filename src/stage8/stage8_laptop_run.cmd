@echo off
rem Stage 8: the laptop step that opens the module tests' outcomes (predictions_stage8.md, pushed before this step).
rem Two codes read the archive in turn, each into its own folder: the study's code (s8_laptop.py with s8_read.py,
rem s8_test.py, a0_structure.py, a0_cellnames.py, a0_read.py and a0_processed.py beside it) and the independent
rem recomputation (ind8_laptop.py, which imports nothing of the study's code). Both check the archive's size and
rem SHA-256 and every entry they read against manifest_files.csv, and stop with a line starting STOP and exit code 3
rem before writing anything if one differs. They read straight from the zip, extract nothing and install nothing,
rem and write derived numbers only: no column of the dataset is copied whole.
rem Beside this file: the scripts above, manifest_files.csv, table5_test_matrix.csv and calibration.csv.
rem It writes into Downloads\stage8_run: main\ and independent\. At most 4 worker processes, one thread each.
setlocal
set "PY=%USERPROFILE%\Downloads\m50_stage5\python\python.exe"
set "ZIP=%USERPROFILE%\Downloads\Full factorial design of experiments dataset for parallel-connected lithium-ion cells imbalanced performance investigation.zip"
set "OUT=%USERPROFILE%\Downloads\stage8_run"
set OMP_NUM_THREADS=1
set OPENBLAS_NUM_THREADS=1
set MKL_NUM_THREADS=1
if not exist "%PY%" (echo Python not found at %PY% & pause & exit /b 1)
if not exist "%ZIP%" (echo Archive not found at %ZIP% & pause & exit /b 1)
for %%F in (s8_laptop.py s8_read.py s8_test.py a0_structure.py a0_cellnames.py a0_read.py a0_processed.py ind8_laptop.py manifest_files.csv table5_test_matrix.csv calibration.csv) do if not exist "%~dp0%%F" (echo %%F is not beside this file & pause & exit /b 1)
if exist "%OUT%" (echo %OUT% exists already; move it aside first & pause & exit /b 1)
mkdir "%OUT%"
"%PY%" -I "%~dp0s8_laptop.py" --archive "%ZIP%" --manifest "%~dp0manifest_files.csv" --table5 "%~dp0table5_test_matrix.csv" --calibration "%~dp0calibration.csv" --out "%OUT%\main" > "%OUT%\main.log" 2>&1
set "E1=%ERRORLEVEL%"
"%PY%" -I "%~dp0ind8_laptop.py" --archive "%ZIP%" --manifest "%~dp0manifest_files.csv" --table5 "%~dp0table5_test_matrix.csv" --calibration "%~dp0calibration.csv" --out "%OUT%\independent" --workers 4 > "%OUT%\independent.log" 2>&1
set "E2=%ERRORLEVEL%"
echo.
echo s8_laptop.py ended with exit code %E1%, ind8_laptop.py with %E2%. Output and logs in %OUT%
pause
