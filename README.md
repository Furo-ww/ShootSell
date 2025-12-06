# AI Конвейер для Генерации Товарных Изображений Ювелирных Изделий

Профессиональная система для автоматической генерации высококачественных товарных фотографий ювелирных изделий с помощью искусственного интеллекта.

## 🌟 Возможности

- **Полная автоматизация**: от загрузки фото до готовых товарных изображений
- **Два типа генерации**: обтравленные фото и фото в контексте
- **Высокое качество**: сохранение деталей, пропорций и материалов
- **Интеллектуальный анализ**: определение атрибутов изделия по фото и описанию
- **Контроль качества**: автоматическая проверка результатов
- **Веб-интерфейс**: удобная работа через браузер

## 🚀 Быстрый старт

### Установка

```bash
# Клонирование репозитория
git clone <repository-url>
cd ai-jewelry-pipeline

# Создание виртуального окружения
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Установка зависимостей
pip install -r requirements.txt
```

### Предзагрузка моделей (рекомендуется перед первым запуском)

Если у вас медленное соединение, заранее предзагрузите модели в кэш Hugging Face, чтобы сервер не тянул их при первом запросе:

```powershell
.venv\Scripts\Activate.ps1
python scripts/preload_models.py
```

Скрипт попытается загрузить `microsoft/git-base-coco` и `runwayml/stable-diffusion-inpainting`, а также попробует скачать SAM чекпоинт в `models/sam_vit_h_4b8939.pth`.

Если у вас есть NVIDIA GPU и вы хотите ускорить инференс, установите CUDA-версию PyTorch вручную (см. раздел ниже).

### Включение Stable Diffusion

По умолчанию тяжёлая модель Stable Diffusion не загружается при старте. Чтобы включить её, установите переменную окружения и перезапустите сервер:

```powershell
setx ENABLE_SD 1
.venv\Scripts\Activate.ps1
python app.py
```

### Запуск

```bash
# Запуск веб-сервера
python app.py

# Приложение будет доступно по адресу: http://localhost:8000
```

Если вы используете виртуальную среду на Windows, сначала активируйте её:

```powershell
.venv\Scripts\Activate.ps1
python app.py
```

## 📋 Требования к системе

### Минимальные
- Python 3.8+
- 8GB RAM
- CPU (медленная обработка)

### Рекомендуемые
- Python 3.11+
- 16GB+ RAM
- NVIDIA GPU с 8GB+ VRAM (быстрая обработка)
- CUDA 11.8+

## 🏗️ Архитектура системы

Система состоит из 4 основных модулей:

### 1. Модуль сегментации (`modules/segmentation.py`)
- Выделение ювелирного изделия из фона
- Поддержка RemBG и SAM моделей
- Точность маски: IoU ≥ 0.92

### 2. Модуль анализа атрибутов (`modules/attribute_analyzer.py`)
- Определение категории, материала, стиля
- Анализ наличия и типа камней
- Извлечение характеристик из текста

### 3. Модуль генерации (`modules/image_generator.py`)
- **Обтравленные изображения**: чистый фон, улучшение качества
- **Контекстные изображения**: размещение в премиальных условиях
- Поддержка Stable Diffusion и шаблонов

### 4. Модуль контроля качества (`modules/quality_controller.py`)
- Оценка сходства с оригиналом (CLIP)
- Проверка геометрии и деталей
- Валидация реализма контекста

## 📖 API Документация

### Основной endpoint

```http
POST /generate
Content-Type: multipart/form-data
```

#### Параметры:
- `images`: Файлы изображений (1-10 шт)
- `description`: Текстовое описание изделия
- `generation_type`: cutout | context | both
- `num_variants`: Количество вариантов (1-5)

#### Ответ:
```json
{
  "status": "success",
  "cutout_images": ["base64..."],
  "context_images": ["base64..."],
  "attributes": {
    "category": "ring",
    "material": "gold",
    "has_stones": true,
    "stone_type": "diamond",
    "style": "classic"
  },
  "zip_link": "/download/session_id",
  "processing_time": 15.2
}
```

### API для интеграции

```http
POST /api/v1/generate
Content-Type: application/json
```

#### Тело запроса:
```json
{
  "images": ["base64..."],
  "description": "Золотое кольцо с бриллиантом",
  "generation_type": "both"
}
```

## 🎨 Использование веб-интерфейса

1. **Загрузка изображений**: перетащите файлы в область загрузки
2. **Описание изделия**: добавьте текстовое описание
3. **Выбор типа генерации**: обтравленные, контекстные или оба
4. **Настройки**: количество вариантов, размер изображений
5. **Генерация**: нажмите кнопку "Сгенерировать изображения"
6. **Результаты**: просмотрите, выберите и скачайте нужные изображения

## 🔧 Конфигурация

### Переменные окружения

```bash
# GPU использование
export CUDA_VISIBLE_DEVICES=0

# Качество генерации
export DIFFUSERS_CACHE_DIR="./cache"

# Максимальный размер файлов
export MAX_FILE_SIZE=10485760  # 10MB
```

### Настройки моделей

```python
# В app.py
class Config:
    # Размеры изображений
    DEFAULT_IMAGE_SIZE = 768
    MAX_IMAGE_SIZE = 1024
    
    # Качество генерации
    NUM_INFERENCE_STEPS = 25
    GUIDANCE_SCALE = 7.5
    
    # Контроль качества
    MIN_CLIP_SIMILARITY = 0.88
    MIN_IOU_SCORE = 0.92
```

## 📊 Метрики качества

Система автоматически оценивает качество генерации:

| Метрика | Требование | Описание |
|---------|------------|----------|
| IoU маски | ≥ 0.92 | Точность сегментации |
| CLIP similarity | ≥ 0.88 | Сходство с оригиналом |
| Детализация | ≥ 4/5 | Качество деталей |
| Реализм контекста | ≥ 4/5 | Естественность окружения |
| Скорость | ≤ 20 сек | Время обработки |

## 🛠️ Разработка

### Структура проекта

```
ai-jewelry-pipeline/
├── app.py                 # Основное приложение FastAPI
├── requirements.txt       # Зависимости
├── README.md             # Документация
├── modules/              # Модули AI-конвейера
│   ├── __init__.py
│   ├── segmentation.py   # Сегментация
│   ├── attribute_analyzer.py  # Анализ атрибутов
│   ├── image_generator.py      # Генерация изображений
│   └── quality_controller.py   # Контроль качества
├── utils/                # Утилиты
│   ├── __init__.py
│   ├── file_utils.py     # Работа с файлами
│   └── image_utils.py    # Обработка изображений
├── static/               # Статические файлы
│   └── css/
│       └── style.css     # Стили веб-интерфейса
├── templates/            # HTML шаблоны
│   └── index.html        # Главная страница
├── temp/                 # Временные файлы
├── models/               # Модели AI
└── cache/                # Кеш диффузии
```

### Добавление новых моделей

1. Создайте модель в соответствующем модуле
2. Добавьте инициализацию в `startup_event()`
3. Обновите обработку в основном pipeline
4. Протестируйте качество

### Тестирование

```bash
# Запуск тестов
pytest tests/

# Проверка качества
python scripts/quality_test.py

# Нагрузочное тестирование
python scripts/load_test.py
```

## 🐛 Устранение проблем

### Распространенные ошибки

1. **CUDA out of memory**
   ```python
   # Уменьшите размер изображения
   image = resize_image(image, max_size=512)
   ```

2. **Модели не загружаются**
   ```bash
   # Проверьте интернет соединение
   # Очистите кеш
   rm -rf ~/.cache/huggingface
   ```

3. **Медленная обработка**
   ```bash
   # Используйте GPU
   export CUDA_VISIBLE_DEVICES=0
   ```

### Логирование

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

logger.info("Processing image...")
```

## 🤝 Вклад в проект

1. Fork репозитория
2. Создайте feature branch
3. Внесите изменения
4. Отправьте Pull Request

### Требования к коду
- Следуйте PEP 8
- Добавляйте docstrings
- Пишите тесты
- Обновляйте документацию

## 📄 Лицензия

MIT License - см. файл LICENSE

## 🙏 Благодарности

- Hugging Face за трансформерные модели
- Stability AI за Stable Diffusion
- Segment Anything Model за сегментацию
- RemBG за удаление фона

## 📞 Поддержка

- GitHub Issues: [repo/issues](https://github.com/repo/issues)
- Email: support@example.com
- Документация: [docs.example.com](https://docs.example.com)

---

**AI Конвейер Ювелирных Изображений** - революция в товарной фотографии!