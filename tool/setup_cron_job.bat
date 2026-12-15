@echo off
chcp 65001 >nul
cd /d "%~dp0.."
echo ============================================================
echo  cron-job.org external timer setup for cls_fengkou feed
echo ============================================================
echo.
echo  You need TWO tokens (neither is saved to any file):
echo   1) GITHUB_PAT   : fine-grained PAT, this repo Actions = read and write
echo   2) CRONJOB_API_KEY : cron-job.org Console ^> Settings ^> API key
echo.
set /P "GITHUB_PAT=Enter GITHUB_PAT: "
set /P "CRONJOB_API_KEY=Enter CRONJOB_API_KEY: "
echo.
python tool\setup_cron_job.py
echo.
set "GITHUB_PAT="
set "CRONJOB_API_KEY="
echo  Tokens cleared from this session.
pause
