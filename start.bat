@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo  Ontology Map - 启动本地服务
echo ============================================
echo.
echo  服务地址：http://127.0.0.1:8765
echo  ① 表格输入：http://127.0.0.1:8765/table
echo  ② 图形展示：http://127.0.0.1:8765/graph
echo.
echo  按 Ctrl+C 停止服务
echo.
python app.py
pause
