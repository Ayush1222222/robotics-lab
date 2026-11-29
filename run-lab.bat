@echo off
REM Runs the robotics-lab loop. Started automatically at login by autostart.bat.
cd /d "%~dp0"
if not exist .orchestrator mkdir .orchestrator
if not exist .orchestrator\test-checkout python orchestrator.py init >> .orchestrator\run.log 2>&1
python orchestrator.py run >> .orchestrator\run.log 2>&1
