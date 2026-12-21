@echo off
chcp 65001 >nul
cd /d "%~dp0.."
echo ============================================================
echo  cron-job.org external timer setup for cls_fengkou feed
echo ============================================================
echo.
echo  GitHub token is read automatically from local git credentials.
echo  You only need ONE input: cron-job.org API key.
echo   (cron-job.org Console ^> Settings ^> API key)
echo   The key is NOT saved to any file.
echo.
set /P "CRONJOB_API_KEY=Enter CRONJOB_API_KEY: "
echo.
python tool\setup_cron_job.py
echo.
set "CRONJOB_API_KEY="
echo  API key cleared from this session.
pause
