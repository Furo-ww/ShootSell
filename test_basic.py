#!/usr/bin/env python3
"""
Базовый тестовый скрипт для проверки установки
"""

import sys
from pathlib import Path

print("=" * 60)
print("ПРОВЕРКА ОКРУЖЕНИЯ ShootSell")
print("=" * 60)

# Проверка Python версии
print(f"\n✓ Python версия: {sys.version}")
print(f"✓ Python path: {sys.executable}")

# Проверка базовых модулей
modules_to_check = [
    'fastapi',
    'uvicorn', 
    'PIL',
    'cv2',
    'numpy',
    'pydantic'
]

print("\n--- Проверка установленных модулей ---")
failed_modules = []
for module_name in modules_to_check:
    try:
        __import__(module_name)
        print(f"✓ {module_name}: OK")
    except ImportError:
        print(f"✗ {module_name}: NOT FOUND")
        failed_modules.append(module_name)

# Проверка директорий
print("\n--- Проверка структуры проекта ---")
required_dirs = [
    'templates',
    'static',
    'modules',
    'utils',
    'models'
]

for dir_name in required_dirs:
    dir_path = Path(dir_name)
    if dir_path.exists():
        print(f"✓ {dir_name}/: OK")
    else:
        print(f"✗ {dir_name}/: NOT FOUND")

print("\n" + "=" * 60)

if failed_modules:
    print(f"\n⚠ Отсутствуют модули: {', '.join(failed_modules)}")
    print("\nДля установки используйте:")
    print(f"pip install {' '.join(failed_modules)}")
else:
    print("\n✓ ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ!")
    print("\nПроект готов к использованию.")
    print("\nДля запуска веб-приложения используйте:")
    print("python app.py")

print("=" * 60)
