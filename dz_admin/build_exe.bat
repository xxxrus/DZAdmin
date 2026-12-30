@echo off
REM ==== Пересборка DZServer.exe ====
REM Требуется установленный Python 3.9+
pip install customtkinter pyinstaller qrcode pillow
REM Атлас карт больше не вшит: разделы «Карта»/«Логи» удалены 30.12.2026.
REM Если карту вернут — вернуть --add-data "maps_atlas;maps_atlas" + вызов assemble_maps_atlas.py
python -m PyInstaller --clean --noconfirm --onefile --windowed --name DZServer --collect-all customtkinter --icon icon.ico --add-data "icon.ico;." --add-data "icons;icons" DZServer.py
echo.
echo Готово! Файл: dist\DZServer.exe
pause
