@echo off
chcp 65001 >nul
echo ============================================
echo Casualties Unknown 中文物品搜索 - 打包脚本
echo ============================================

set OUTPUT_DIR=dist
set APP_NAME=EXP玩偶_中文物品搜索

if exist "%OUTPUT_DIR%" (
    rmdir /s /q "%OUTPUT_DIR%"
)

pyinstaller ^
    --onedir ^
    --windowed ^
    --name "%APP_NAME%" ^
    --icon "resources\_v4_data\exp_plush.ico" ^
    --add-data "resources\CasualtiesUnknown_Data;resources\CasualtiesUnknown_Data" ^
    --add-data "resources\item_textures;resources\item_textures" ^
    --add-data "resources\_v4_data;resources\_v4_data" ^
    --add-data "resources\texture_map.json;resources" ^
    --add-data "config;config" ^
    --hidden-import "PIL" ^
    --hidden-import "PIL.Image" ^
    --hidden-import "PIL.ImageTk" ^
    --hidden-import "tkinter" ^
    --hidden-import "tkinter.ttk" ^
    --hidden-import "json" ^
    --hidden-import "gzip" ^
    --hidden-import "base64" ^
    --hidden-import "hashlib" ^
    --hidden-import "re" ^
    --hidden-import "core" ^
    --hidden-import "core.config_manager" ^
    --hidden-import "core.command_builder" ^
    --hidden-import "core.item_db" ^
    --hidden-import "ui" ^
    --hidden-import "ui.main_window" ^
    --hidden-import "ui.medical_panel" ^
    --hidden-import "ui.search_panel" ^
    --hidden-import "ui.config_panel" ^
    --clean ^
    main.py

if %ERRORLEVEL% equ 0 (
    echo.
    echo ============================================
    echo 打包成功！输出目录: %OUTPUT_DIR%\%APP_NAME%\
    echo ============================================
) else (
    echo.
    echo ============================================
    echo 打包失败，请检查错误信息。
    echo ============================================
)

pause
