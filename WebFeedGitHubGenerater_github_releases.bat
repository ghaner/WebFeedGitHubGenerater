@echo off
python "%~dp0feeds\github_releases\update.py"
if errorlevel 1 goto fail
python "%~dp0test\verify_github_releases_feed.py"
if errorlevel 1 goto fail
start "" "%~dp0report\github_releases_feed_20261201.html"
exit /b 0
:fail
echo Verification failed. Report was not opened.
exit /b 1
