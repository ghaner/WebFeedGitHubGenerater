@echo off
REM ============================================================
REM  WebFeedGitHubGenerater - cls_fengkou one-click launcher (ASCII only)
REM  1) Run cls_fengkou single-source update against the live API
REM  2) Verify the generated cls_fengkou.xml (48 checks)
REM  3) Open the delivery report in the default browser
REM  4) Close this window automatically
REM  Feed URL: https://ghaner.github.io/WebFeedGitHubGenerater/cls_fengkou.xml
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

echo [1/3] Running cls_fengkou update script (live API)...
"%PY%" "feeds\cls_fengkou\update.py"
if errorlevel 1 (
  echo [WARN] Update script returned non-zero; opening report anyway.
)

echo [2/3] Verifying cls_fengkou.xml ...
"%PY%" "test\verify_cls_fengkou.py"
if errorlevel 1 (
  echo [WARN] Verification reported failures; see log above.
)

echo [3/3] Opening delivery report...
start "" "report\cls_fengkou_feed_20261210.html"
exit
