@echo off
rem Driver Updater'ni bitta EXE fayl qilib yig'adi: dist\DriverUpdater.exe
rem Talab: Windows va Python 3.10+ (python.org dan, "Add python.exe to PATH" belgilangan).
chcp 65001 >nul
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python topilmadi. python.org dan o'rnating va "Add python.exe to PATH" ni belgilang.
    goto fail
)

echo [1/4] Kutubxonalar va sinovlar...
python -m pip install --quiet -r requirements.txt pytest pyinstaller
if errorlevel 1 goto fail
python -m pytest -q
if errorlevel 1 (
    echo Sinovlar o'tmadi, EXE yig'ilmaydi.
    goto fail
)

echo [2/4] EXE yig'ilmoqda (bir necha daqiqa ketishi mumkin)...
rem --noupx: siqilmagan EXE antivirus tomonidan kamroq shubha uyg'otadi.
rem --uac-admin: drayver o'rnatish va zaxira uchun administrator huquqi so'raladi.
python -m PyInstaller --noconfirm --clean --onefile --noconsole --noupx --uac-admin ^
    --name DriverUpdater --version-file packaging\version_info.txt ^
    --paths . run_driver_updater.pyw
if errorlevel 1 goto fail

echo [3/4] Nazorat yig'indisi (SHA-256) yozilmoqda...
powershell -NoProfile -Command "(Get-FileHash 'dist\DriverUpdater.exe' -Algorithm SHA256).Hash.ToLower() + '  DriverUpdater.exe' | Set-Content -Encoding ascii 'dist\DriverUpdater.exe.sha256'"
if errorlevel 1 goto fail

echo [4/4] Tayyor: dist\DriverUpdater.exe
echo.
pause
exit /b 0

:fail
echo.
echo Xatolik yuz berdi. Yuqoridagi xabarni o'qing.
pause
exit /b 1
