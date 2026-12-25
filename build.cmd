@echo off
cd /d "%~dp0"
if not defined VSCMD_VER call "C:\Program Files (x86)\Microsoft Visual Studio\2019\Community\VC\Auxiliary\Build\vcvars64.bat"
cl /utf-8 /O2 /MT /D_CRT_SECURE_NO_WARNINGS server.c /Fe:Parts.exe /Fo:"%TEMP%\parts-server.obj" ws2_32.lib shell32.lib
if errorlevel 1 exit /b 1
if not exist docs mkdir docs
Parts.exe --pages > docs\index.html
