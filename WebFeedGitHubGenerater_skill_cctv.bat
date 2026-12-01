@echo off
cd /d "%~dp0"
echo [1/3] Verifying CCTV column skill templates with real data ...
python test\verify_cctv_template.py
if errorlevel 1 goto fail
echo [2/3] Opening delivery report ...
start "" "report\cctv_column_skill_20261129.html"
echo [3/3] Done. This window closes automatically.
exit /b 0
:fail
echo [FAIL] Template verification failed. See output above.
pause
exit /b 1
