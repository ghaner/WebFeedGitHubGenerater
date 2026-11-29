@echo off
REM ============================================================
REM  WebFeedGitHubGenerater - one-click launcher (ASCII only)
REM  1) Run cctv_jkzg single-source update against the live API
REM  2) Verify the generated cctv_jkzg.xml
REM  3) Open the delivery report in the default browser
REM  4) Close this window automatically
REM  Use publish.bat to refresh all 6 feeds and push to GitHub.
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

echo [1/3] Running cctv_jkzg update script (live API)...
"%PY%" "feeds\cctv_jkzg\update.py"
if errorlevel 1 (
  echo [WARN] Update script returned non-zero; opening report anyway.
)

echo [2/3] Verifying cctv_jkzg.xml ...
"%PY%" "test\verify_cctv_jkzg_feed.py"
if errorlevel 1 (
  echo [WARN] Verification reported failures; see log above.
)

echo [3/3] Opening delivery report...
start "" "report\cctv_jkzg_feed_20261130.html"
exit
