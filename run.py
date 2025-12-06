#!/usr/bin/env python3
"""
Скрипт запуска AI-конвейера
"""

import os
import sys
import uvicorn
import argparse
from pathlib import Path

def setup_environment():
    """Настройка окружения"""
    # Установить кодировку UTF-8 для Windows
    if sys.platform == "win32":
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    # Создание необходимых директорий
    directories = [
        "temp/uploads",
        "temp/results", 
        "temp",
        "models",
        "cache",
        "static",
        "templates"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    # Установка переменных окружения
    os.environ.setdefault("PYTHONPATH", str(Path.cwd()))
    
    print("[OK] Окружение настроено")

def check_dependencies():
    """Проверка зависимостей"""
    try:
        import fastapi
        import uvicorn
        import torch
        import transformers
        import diffusers
        import cv2
        import PIL
        import rembg
        print("[OK] Основные зависимости установлены")
        return True
    except ImportError as e:
        print(f"[ERROR] Отсутствует зависимость: {e}")
        print("Установите зависимости: pip install -r requirements.txt")
        return False

def main():
    """Основная функция"""
    parser = argparse.ArgumentParser(description="AI Конвейер Ювелирных Изображений")
    parser.add_argument("--host", default="0.0.0.0", help="Хост сервера")
    parser.add_argument("--port", type=int, default=8000, help="Порт сервера")
    parser.add_argument("--reload", action="store_true", help="Автоперезагрузка")
    parser.add_argument("--workers", type=int, default=1, help="Количество воркеров")
    parser.add_argument("--dev", action="store_true", help="Режим разработки")
    
    args = parser.parse_args()
    
    print("[INFO] Starting AI pipeline...")
    
    # Настройка окружения
    setup_environment()
    
    # Проверка зависимостей
    if not check_dependencies():
        sys.exit(1)
    
    # Настройки запуска
    uvicorn_config = {
        "app": "app:app",
        "host": args.host,
        "port": args.port,
        "reload": args.reload,
        "workers": args.workers if not args.reload else 1,
        "log_level": "info" if not args.dev else "debug"
    }
    
    print(f"[INFO] Server will run on http://{args.host}:{args.port}")
    print(f"[INFO] API docs: http://{args.host}:{args.port}/docs")
    print(f"[INFO] Web interface: http://{args.host}:{args.port}/")
    
    # Запуск сервера
    try:
        uvicorn.run(**uvicorn_config)
    except KeyboardInterrupt:
        print("\n[INFO] Server stopped")
    except Exception as e:
        print(f"[ERROR] Server startup failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()