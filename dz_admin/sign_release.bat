@echo off
REM ==== Подпись DZAdmin.exe цифровым сертификатом ====
REM Нужен signtool (входит в Windows SDK) и сертификат.
setlocal
set EXE=dist\DZAdmin.exe
if not exist "%EXE%" (
  echo Нет %EXE% — сначала запусти build_exe.bat
  exit /b 1
)
where signtool >nul 2>nul
if errorlevel 1 (
  echo signtool НЕ найден. Установи Windows SDK ^(Signing Tools^)
  echo или подпиши на другой машине с signtool.
  exit /b 1
)
if "%~1"=="store" (
  REM подпись из личного хранилища: sign_release.bat store "Имя сертификата"
  signtool sign /s My /n "%~2" /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 "%EXE%"
) else if "%~1"=="" (
  REM подпись из хранилища по издателя — первый подходящий сертификат
  signtool sign /as /s My /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 "%EXE%"
) else (
  REM подпись PFX-файлом: sign_release.bat путь\к.pfx [пароль]
  signtool sign /f "%~1" /p "%~2" /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 "%EXE%"
)
if errorlevel 1 (
  echo ОШИБКА подписи. Проверь сертификат/пароль.
  exit /b 1
)
echo.
echo Подписано: %EXE%
signtool verify /pa /v "%EXE%" | findstr /i "successfully"
endlocal
