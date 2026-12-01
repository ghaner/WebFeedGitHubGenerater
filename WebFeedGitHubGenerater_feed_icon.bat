@echo off
cd /d "%~dp0"
echo [1/3] Verifying feed icon methodology with real sites ...
python test\verify_feed_icon_method.py
if errorlevel 1 goto fail
echo [2/3] Opening delivery report ...
start "" "report\feed_icon_method_20261129.html"
echo [3/3] Done. This window closes automatically.
exit /b 0
:fail
echo [FAIL] Verification failed. See output above.
pause
exit /b 1
