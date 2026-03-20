@echo off
chcp 65001 >nul
echo ============================================================
echo YOLO校园监控异常行为检测系统 - 启动脚本
echo ============================================================
echo 使用Anaconda yolov8环境 (支持CUDA GPU加速)
echo ============================================================

D:\Anaconda_envs\envs\yolov8\python.exe run.py

pause
