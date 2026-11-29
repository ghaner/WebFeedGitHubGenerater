@echo off
REM ============================================================
REM  WebFeedGitHubGenerater - one-click launcher (ASCII only)
REM  1) Run cctv_bjjt single-source update against the live API
REM  2) Open the delivery report in the default browser
REM  3) Close this window automatically
REM  Use publish.bat to refresh all 5 feeds and push to GitHub.
REM ============================================================
cd /d "%~dp0"

where python >nul 2>nul && set "PY=python"
if not defined PY (
  where py >nul 2>nul && set "PY=py"
)
if not defined PY (
  echo [ERROR] Python not found. Install Python 3.6+ first.
  pause & exit /b 1
)

echo [1/2] Running cctv_bjjt update script (live API)...
"%PY%" "feeds\cctv_bjjt\update.py"
if errorlevel 1 (
  echo [WARN] Update script returned non-zero; opening report anyway.
)

echo [2/2] Opening delivery report...
start "" "report\cctv_bjjt_feed_20261129.html"
exit
