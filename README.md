# Unisat Access

Библиотека для организации пользовательского доступа к данным спутниковых архивов, реализованных по технологии UNISAT.

## Назначение

Доступ к архивам спутниковых данных ЦКП «ИКИ-Мониторинг», построенным по технологии UNISAT, реализуется через служебные программные компоненты. Они работают напрямую с ядром системы — сервером метаданных, файловым хранилищем и сервисом растровых продуктов. Для задач, под которые эти компоненты создавались, такой подход оптимален. Но если открывать доступ пользователям и более широкому кругу специалистов, в том числе сотрудникам отдела и института, проявляются его минусы. Он сложен: высокий порог входа, необходимость отдельной настройки доступа. Он небезопасен: пользователь может — намеренно или случайно — выполнить действия, влияющие на работу системы. Кроме того, на нём затруднено разграничение доступа к данным в соответствии с принятой политикой.

`unisat_access` устраняет эти проблемы: пользователь работает не с ядром напрямую, а через сервисы-посредники. Решение в целом изолирует пользователя от внутренней реализации, а разработчики платформы получают возможность изменять её, не затрагивая пользовательские скрипты. Это решение, в частности, хорошо подходит для работы со студентами и аспирантами.

Одна из главных целевых задач — работа библиотеки в пользовательском контейнере на кластере Центра коллективного пользования. Именно такой режим позволяет предоставлять доступ к архивам, не открывая пользователям прямой доступ к ядру системы.

## Возможности библиотеки

Библиотека реализована на языке Python, который широко распространён и используется в том числе в научной среде. Одним из ключевых требований при её разработке было обеспечение низкого порога входа, поэтому все основные абстракции построены так, чтобы работа с данными читалась как последовательность понятных шагов.

**Параметры запроса.** Работа начинается с формирования запроса к архиву. Параметры собираются либо из готовых пресетов коллекций, либо задаются вручную, а собственный набор можно сохранить и переиспользовать как пользовательский пресет. Корректность значений проверяется автоматически по схеме, которую библиотека получает с сервера, — это избавляет от типичных ошибок в датах, области интереса и списке продуктов. Там же доступна справочная информация: описание параметров, перечень продуктов и каналов прибора с длинами волн и разрешением.

**Поиск и метаданные.** По сформированному запросу библиотека получает набор сцен и предоставляет его как обычную коллекцию — можно узнать количество найденных сцен, пройти по ним по очереди или обратиться к нужной напрямую. У каждой сцены доступны её основные характеристики: дата и время съёмки, спутник, прибор, станция приёма и список продуктов.

**Работа со сценой.** Данные из архива можно получать двумя разными способами.

Первый — скачивание исходных файлов. Сцена предоставляет доступ к своим фрагментам и умеет преобразовывать их в ссылки двух видов: обычные HTTP и специальные, пригодные для чтения пространственных данных напрямую, без предварительного скачивания. Фрагменты можно скачать целиком, сохранив как исходную структуру каталогов, так и в плоском виде.

Второй — получение готовых информационных продуктов по области интереса: как отдельных, так и всех сразу. Продукты бывают физическими и виртуальными. Виртуальные не хранятся в архиве, а строятся по запросу на основе прописанных для них правил.

**Сборка снимков по области интереса.** Отдельная абстракция отвечает за приведение сцены к единому растру: фрагменты склеиваются в один файл, обрезаются по заданной области, при необходимости приводятся к единому разрешению и пересчитываются выбранным методом. Результат сохраняется вместе со служебными файлами и, по желанию, с обзорным изображением для быстрого просмотра. Эта часть требует установленного GDAL; базовый доступ к данным работает без него.

**Обработка данных.** Дополнительно библиотека включает модули для расчёта спектральных индексов — как готовых, так и настраиваемых пользователем, — и для работы с масками: их можно получить из файла, из массива или построить по классам сцен, комбинировать и инвертировать, а затем применять к данным.

**Воспроизводимость.** Результаты работы — скачанные данные, продукты, обработанные файлы — сопровождаются служебными файлами с параметрами запроса и логом по сценам. Это позволяет позже понять, как именно был получен результат, и повторить его.

## Основные сценарии использования

1. **Песочница** — интерактивная среда для поиска сцен, изучения метаданных и пробной обработки.
2. **Запуск готовых задач через GitLab** — отлаженный сценарий оформляется как задача и выполняется воспроизводимо, без ручных шагов.
3. **Установка на рабочий компьютер или произвольный сервер** — библиотека не привязана к контейнеру и ставится в обычном порядке.

При развёртывании в контейнере на кластере коллективного пользования предполагается размещение пользовательских данных во внешнем хранилище; доступ к нему возможен по протоколу S3 либо через NFS.

## Структура проекта

```text
📁unisat_access
├── 📁unisat_api
│   ├── config.py                   # Настройки, переменные окружения
│   ├── exceptions.py               # Исключения библиотеки
│   ├── parameters.py               # Класс Parameters для формирования параметров запроса метаданных
│   ├── metadata.py                 # Класс Metadata для получения метаданных и работы с ними
│   └── scene.py                    # Класс Scene: скачивание фрагментов и получение продуктов
├── 📁processing
│   ├── 📁gdal
│   │   ├── utils.py                # Чтение/запись GeoTIFF, утилиты
│   │   └── scene.py                # GDALScene (склейка, обрезка)
│   ├── 📁indices
│   │   ├── base.py                 # SpectralIndex, IndexCalculator
│   │   └── sentinel2.py            # Sentinel2Indices, compute_ndvi и др.
│   └── 📁masks
│       ├── base.py                 # Mask (универсальный класс)
│       └── sentinel2.py            # SCL маски для Sentinel-2
├── 📁presets
│   ├── 📁collections               # Параметры (пресеты) коллекций (sentinel2_boa и др.)
│   └── 📁user_presets              # Пользовательские пресеты
├── 📁examples
│   ├── parameters_demo.py          # Демо работы с Parameters
│   ├── metadata_demo.py            # Демо работы с Metadata и Scene
│   ├── products_demo.py            # Демо получения растровых продуктов (PNG)
│   ├── indices_demo.py             # Демо спектральных индексов
│   ├── masks_demo.py               # Демо работы с масками
│   ├── gdal_bare_demo.py           # Пример использования GDAL без надстроек
│   ├── gdal_resample_demo.py       # Демо режимов resample_to в GDALScene.save_products
│   ├── gdal_s3_demo.py             # Чтение/запись GeoTIFF в S3 через GDAL (/vsis3)
│   └── s3_files_demo.py            # Загрузка/скачивание файлов и каталогов в S3 (без GDAL)
├── 📁data                          # Рабочая директория (не отслеживается в git)
│   ├── 📁_download                 # Скачанные фрагменты
│   ├── 📁_product                  # Полученные физические и виртуальные продукты
│   └── ...                         # Пользовательские поддиректории
├── 📁tests                         # Тесты (pytest, без обращения к серверам)
│   ├── conftest.py                 # Переменные окружения, фикстуры, tmp-каталоги
│   ├── fakes.py                    # Подмена HTTP и заглушки
│   └── fixtures                    # Ответы серверов в виде JSON
├── .env.example                    # Пример переменных окружения
├── pytest.ini                      # Настройки pytest (маркеры gdal/live)
├── requirements-dev.txt            # Зависимости для тестов
├── README.md                       # Документация
└── requirements.txt                # Зависимости
```

## Демонстрационные скрипты

В каталоге `examples/` лежат небольшие самодостаточные скрипты — образцы типовых задач. Запускаются из корня проекта: `python examples/<имя>.py`. Всем нужен `.env` (см. раздел «Настройка»); скриптам с GDAL — установленный GDAL, работающим с S3 — настроенное S3-хранилище.

| Скрипт | Что показывает | Доп. требования |
|---|---|---|
| `parameters_demo.py` | `Parameters`: пресеты коллекций, ручные параметры, валидация, справочная информация | — |
| `metadata_demo.py` | `Metadata`/`Scene`: поиск сцен, итерация, фрагменты, HTTP- и vsicurl-ссылки | — |
| `products_demo.py` | Получение растровых продуктов (PNG) по области: физических и виртуальных | — |
| `indices_demo.py` | Расчёт спектральных индексов (NDVI/EVI и др., пользовательский индекс) | — |
| `masks_demo.py` | Маски: построение из SCL, комбинирование/инверсия, применение, сохранение (в т.ч. в S3) | — |
| `gdal_bare_demo.py` | Низкоуровневое чтение фрагментов через GDAL по HTTP/vsicurl, без `processing` | GDAL |
| `gdal_resample_demo.py` | Режимы `resample_to`/`resample_method` в `GDALScene.save_products` (локально и в S3) | GDAL |
| `gdal_s3_demo.py` | Чтение/запись GeoTIFF напрямую в S3 через `/vsis3` (`configure_gdal_s3`, `gdal_vsi_path`) | GDAL, S3 |
| `s3_files_demo.py` | Загрузка/скачивание файлов и каталогов через `S3Tool` (без GDAL), листинг, проверка целостности по sha256 | S3 |

## Установка

### Требования

```requirements
requests>=2.28.0
python-dotenv>=1.0.0
numpy>=1.24.0
scipy>=1.10.0
Pillow>=10.0.0
boto3>=1.28.0
```

**Примечание:** Для использования библиотек `unisat_api` достаточно модулей `requests` и `python-dotenv`.

### Варианты установки GDAL

* Linux: `sudo apt install gdal-bin libgdal-dev python3-gdal`
* Windows: `OSGeo4W`
* Windows: `pip install gdal --index-url https://nathanjmcdougall.github.io/geospatial-wheels-index/`
* Windows: Использование Python из `QGIS`

### Настройка

Создайте файл `.env` в корне проекта (указаны фиктивные адреса):

```dotenv
METADATA_URL=http://10.10.10.10:8085
NGINX_URL=http://10.10.10.10:8095
PRODUCT_BASE_URL=http://some.ru/smiswms
UKEY=ваш_ключ
```

Опционально, для записи результатов в S3:

```dotenv
S3TOOL_BUCKET=my-bucket
S3TOOL_BASE=optional/prefix
AWS_ENDPOINT_URL=https://s3.example.com
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_S3_ADDRESSING_STYLE=path
```

Если S3 не настроен, работа идёт только с локальной директорией `data/`.

## Основные классы `unisat_api`

### Импорт библиотек

```python
import sys
sys.path.insert(0, "путь/к/unisat_access")
from unisat_api import Parameters, Metadata
```

### Parameters

Класс Parameters — формирование параметров запроса к серверу метаданных с поддержкой коллекций, пользовательских пресетов и валидацией.

```python
# Список доступных коллекций
print(Parameters.list_presets())

# Формирование параметров запроса на метаданные для указанной коллекции
params = Parameters(collection="sentinel2_boa", params={
    "dt_from": "2024-01-01 00:00:00",
    "dt": "2024-01-02 00:00:00",
    "bbox": [41, 41, 45, 45],
    "limit": 100,
    "products": ["channel8_l2a", "channel4_l2a", "v_color"],
    "max_cloudiness": 80
})

# Текстовый вывод справочной информации о продуктах и приборах в заданном пресете
params.print_products_info()

# Получить параметры в виде словаря
print(params.to_dict())

# Изменение параметра
params.set("limit", 10)
print(params.get("limit"))

# Информация о параметрах
print(params.get_required_params())
print(params.get_parameters_description())

# Сохранение пользовательского пресета
params.save("my_query")

# Загрузка пользовательского пресета
params2 = Parameters(user_preset="my_query")
print(params2.to_dict())

# Переопределение параметров пользовательского пресета
params3 = Parameters(user_preset="my_query", params={
    "max_cloudiness": 60,
    "limit": 20
})
print(params3.to_dict())
```

Обязательные параметры запроса: `dt`, `dt_from`, `products`, `bbox`, `devices`. При нарушении этих правил выбрасывается `ParameterError` с перечнем ошибок и описанием параметров.

### Metadata

Класс Metadata — загрузка метаданных на основе параметров запроса и итерация по сценам.

```python
# Формирование набора параметров
params = Parameters(collection="sentinel2_boa", params={
    "dt_from": "2024-01-01 00:00:00",
    "dt": "2024-01-10 00:00:00",
    "bbox": [43, 43, 45, 45],
    "products": ["channel8_l2a", "channel4_l2a"],
    "limit": 2,
    "max_cloudiness": 50
})

# Загрузка метаданных
metadata = Metadata(params)
print(f"Найдено сцен: {len(metadata)}")

# Итерация по сценам
for scene in metadata:
    print(scene.dt, scene.satellite)

# Доступ по индексу
scene = metadata[0]
print(f"Сцена: {scene.dt} | {scene.satellite} | {scene.device}")
print(f"Доступные продукты: {list(scene.products.keys())}")
```

### Scene

Класс Scene — работа со сценой: получение фрагментов, HTTP/VSICURL-ссылок, скачивание исходных данных и получение растровых продуктов (PNG) по области.

**Примечание:** Продукты, начинающиеся с `_` или `v_`, считаются виртуальными.
Для них `get_fragments()` выдаёт предупреждение, методы `get_products*` работают штатно.

Скачанные фрагменты сохраняются в `data/_download/<download_subdir>/`, продукты — в `data/_product/<products_subdir>/`.

```python
# Получение фрагментов с путями к файлам
fragments = scene.get_fragments()
print(f"Фрагментов: {len(fragments)}")
for i, frag in enumerate(fragments):
    print(f"Фрагмент {i}: {frag}")

# Преобразование в HTTP ссылки
http_frag = scene.to_http(fragments[0])
for product, url in http_frag.items():
    print(f"{product}: {url}")

# Преобразование в vsicurl для GDAL
vsicurl_frag = scene.to_vsicurl(fragments[0])

# Скачивание файлов
# С оригинальной структурой
result = scene.download(download_subdir="my_download")
# В плоскую структуру (все файлы в одной папке)
result = scene.download(download_subdir="my_download_flat", flat=True)

# Результат содержит информацию о скачивании
print(f"Директория: {result['download_dir']}")
print(f"Скачано файлов: {len(result['files'])}")

# Получение физических или виртуальных продуктов в виде растра PNG
scene.get_product(product="v_color", products_subdir="products_demo", max_size=1024)
scene.get_products(products=["channel8_l2a", "channel4_l2a"], products_subdir="products_demo", max_size=1024)
scene.get_all_products(products_subdir="products_demo", max_size=1024)
```

## Расширения для обработки данных `processing`

### GDALScene

Требует установки GDAL. Позволяет склеивать фрагменты сцены в один файл, обрезать по bbox и пересэмплировать.

Результат сохраняется локально в `data/<data_subdir>/` либо выгружается в S3 в префикс `<s3_subdir>` (параметры взаимоисключающие, один из них обязателен). Служебные файлы (`_params.json`, `_metadata.txt`) пишутся рядом с результатом.

При использовании `s3_subdir` файлы сначала записываются локально в `data/s3/<s3_subdir>/`, затем выгружаются в S3 через `s3tool` и удаляются локально. Если выгрузка не удалась — локальные файлы остаются для разбора.

```python
from processing import GDALScene

# Создаём параметры запроса (bbox в WGS84 градусах)
params = Parameters(collection="sentinel2_boa", params={
    "dt_from": "2024-08-01 00:00:00",
    "dt": "2024-08-30 00:00:00",
    "bbox": [39, 54, 40, 55],  # Рязань в градусах
    "products": ["channel8_l2a", "channel4_l2a"],
    "limit": 2,
    "max_cloudiness": 20
})

# Загружаем метаданные
metadata = Metadata(params)

# Обрабатываем сцены
for scene in metadata:
    gdal_scene = GDALScene(scene)

    # Склеиваем фрагменты, обрезаем по bbox, сохраняем локально
    result = gdal_scene.save_products(
        data_subdir="ryazan_processed",
        resample_to="highest",      # все продукты к лучшему (мельчайшему) разрешению
        resample_method="bilinear", # метод пересэмплинга
        qlook=True
    )

    print(f"Сохранено: {result['files']}")

    # Или сразу в S3 (вместо data_subdir указываем s3_subdir)
    result = gdal_scene.save_products(
        s3_subdir="ryazan_processed",
        resample_to="highest",
        resample_method="bilinear",
    )
    print(f"Загружено в S3: {result['files']}")

# Результат в data/ryazan_processed/
#   _params.json      - параметры запроса и обработки
#   _metadata.txt     - лог по сценам
#   20240828_084506_channel8_l2a.tif
#   20240828_084506_channel4_l2a.tif
```

Параметры метода `save_products`:

| Параметр        | Тип                         | Описание                                                                          |
|-----------------|-----------------------------|-----------------------------------------------------------------------------------|
| data_subdir     | Optional[str]               | Поддиректория внутри data/ (взаимоисключающая с s3_subdir)                        |
| s3_subdir       | Optional[str]               | Префикс в S3 (взаимоисключающий с data_subdir)                                    |
| products        | Optional[List[str]]         | Список продуктов для обработки (None → все продукты сцены)                        |
| bbox            | Optional[List[float]]       | [minx, miny, maxx, maxy] в WGS84 градусах (None → из параметров сцены)            |
| resample_to     | Optional[Union[str, float]] | None — не менять; `highest` — меньше метров (лучше); `lowest` — больше метров (хуже); число — метры |
| resample_method | str                         | Метод пересэмплинга: `nearest`, `bilinear`, `cubic` (по умолчанию `nearest`)      |
| qlook           | bool                        | Если True, создать обзорное изображение (PNG) рядом с GeoTIFF                     |

### Mask

Универсальный класс Mask позволяет загружать и применять маски из любых источников.

```python
from processing.masks import Mask

# Загрузка маски из файла
mask = Mask.from_file("path/to/mask.tif")

# Загрузка из numpy массива
mask = Mask.from_array(binary_array)

# Комбинирование масок
combined = mask1 & mask2  # логическое И
combined = mask1 | mask2  # логическое ИЛИ
inverted = ~mask          # инверсия

# Применение маски к данным
masked_array = mask.apply_to_array(array)
mask.apply_to_file("input.tif", "output.tif")

# Сохранение маски локально (путь относительно data/)
mask.save(data_path="masks/clean/scl_clean", save_png=True)

# Сохранение маски в S3 (путь относительно S3TOOL_BASE)
mask.save(s3_path="masks/scl_clean", save_png=True)
```

### Спектральные индексы

Результаты сохраняются в `data/<data_subdir>/`.

```python
from processing.indices import compute_ndvi, compute_evi, Sentinel2Indices, SpectralIndex, compute_index

# Быстрый NDVI
result = compute_ndvi(scene, "ndvi_results")

# NDVI с обзорным изображением
result = compute_ndvi(scene, "ndvi_results", save_png=True)

# Пользовательский индекс
my_index = SpectralIndex(
    name="MY_INDEX",
    expression="(nir - red) / (nir + red + 0.1)",
    bands={"nir": "channel8_l2a", "red": "channel4_l2a"},
    scale=10000
)
result = compute_index(scene, my_index, "custom_results")
```

Все операции (`compute_ndvi`, `compute_evi` и др.) принимают `save_png` (создать PNG-превью), `keep_tmp` (оставить временные файлы после успеха) и `resample_to`/`resample_method` — приведение каналов к одному растру (`"highest"`, `"lowest"` или число метров). Для NDMI и NBR, где NIR 10 м складывается с SWIR 20 м, по умолчанию используется `resample_to="lowest"`: результат остаётся в 20 м без интерполяции SWIR. Если каналы попали на разные сетки, а `resample_to` не задан, расчёт останавливается с ошибкой, а не выдаёт искажённый результат.

### Маски для Sentinel-2 (SCL)

```python
from processing.masks import get_scl_mask_for_scene, SCL_GOOD_CLASSES

# Создание маски из SCL
mask = get_scl_mask_for_scene(
    scene,
    data_subdir="mask_demo",
    good_classes=SCL_GOOD_CLASSES['vegetation_water'],
    dilate_clouds=2,
    dilate_shadows=3
)

# Применение маски к индексу
result = compute_ndvi(scene, "ndvi_clean", mask=mask)
```

## Тесты

Тесты работают без доступа к серверам: HTTP-запросы подменяются локальной заглушкой, GDAL-тесты используют синтетические GeoTIFF, поэтому набор можно запускать где угодно.

```bash
pip install -r requirements-dev.txt
python -m pytest                 # все тесты
python -m pytest -m "not gdal"   # в окружении без GDAL
```

Тесты, помеченные `xfail`, фиксируют известные дефекты: когда дефект исправлен, тест становится `XPASS` — это сигнал снять маркер. Тесты для проверки на реальных данных помечаются `live` и запускаются отдельно: `python -m pytest -m live` с рабочим `.env`.

## Работа с S3

Все операции с хранилищем выполняет класс `S3Tool` из `s3tool.py`. Настройки берутся из `.env` рядом с `s3tool.py`: `S3TOOL_BUCKET`, `S3TOOL_BASE`, `AWS_ENDPOINT_URL`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_ADDRESSING_STYLE`. Все пути в методах задаются относительно `S3TOOL_BASE`. Чтобы ошибки можно было перехватывать, создавайте объект с `raise_on_fatal=True` (по умолчанию фатальная ошибка печатается в stderr и вызывает `sys.exit(1)`).

```python
from s3tool import S3Tool

tool = S3Tool(raise_on_fatal=True)
```

### Выгрузка в S3

```python
# Загрузить один файл: имя сохраняется, попадает в указанный родитель
tool.upload_file("data/masks/scl_clean.tif", "masks")

# Загрузить набор файлов в один префикс (по умолчанию локальные копии удаляются)
tool.upload_files(
    ["data/masks/scl_clean.tif", "data/masks/scl_clean.png"],
    "masks",
    keep=True,          # keep=True -- оставить локальные копии
)

# Загрузить каталог как объект: <basename>/... в приёмнике
tool.upload_dir("data/ndvi_20240828", "results")

# Записать объект из памяти
tool.upload_file_from_memory("misc/readme.txt", b"hello")
```

### Скачивание из S3

```python
# Скачать один объект: имя сохраняется, кладётся в указанный локальный каталог
tool.download_file("masks/scl_clean.tif", "data/masks")

# Скачать каталог целиком в <local_base_dir>/<basename>/
tool.download_dir("results/ndvi_20240828", "data", overwrite=True)

# Прочитать объект в память (bytes)
data = tool.download_file_to_memory("misc/readme.txt")

# Проверка наличия, листинг, удаление
tool.file_exists("masks/scl_clean.tif")
tool.list_files("masks", recursive=True)       # -> пути относительно S3TOOL_BASE
tool.list_dirs("results")
tool.remove_file("misc/readme.txt")
tool.remove_dir("results/ndvi_20240828")
```

Готовый воспроизводимый пример выгрузки и скачивания файлов и каталогов (без GDAL) — `examples/s3_files_demo.py`.

### Чтение и запись через GDAL напрямую из S3 (`/vsis3`)

GDAL умеет открывать объекты в бакете по пути `/vsis3/<bucket>/<key>` без промежуточного скачивания на диск. Помощник `configure_gdal_s3()` переносит настройки из того же `.env` в опции GDAL, а `gdal_vsi_path()` собирает путь с учётом `S3TOOL_BUCKET`/`S3TOOL_BASE`.

```python
from osgeo import gdal, osr
from s3tool import configure_gdal_s3, gdal_vsi_path

gdal.UseExceptions()
configure_gdal_s3()                       # читает .env рядом с s3tool.py

# Чтение объекта напрямую из S3 (без download)
ds = gdal.Open(gdal_vsi_path("results/20240828_channel8_l2a.tif"))
arr = ds.GetRasterBand(1).ReadAsArray()
ds = None

# Запись результата сразу в S3
drv = gdal.GetDriverByName("GTiff")
out = drv.Create(gdal_vsi_path("results/out.tif"), 100, 100, 1, gdal.GDT_Float32,
                 options=["COMPRESS=LZW"])
out.SetGeoTransform((0.0, 1.0, 0.0, 0.0, 0.0, -1.0))
srs = osr.SpatialReference()
srs.ImportFromEPSG(4326)
out.SetProjection(srs.ExportToWkt())
out.GetRasterBand(1).WriteArray(arr)
out = None                                # закрытие инициирует PUT в S3
```

Параметры `configure_gdal_s3(bucket=..., base=..., env_file=..., debug=True)` позволяют переопределить бакет/префикс, указать другой `.env` и включить отладочный вывод GDAL. Помощник не обязателен: те же опции можно выставить вручную через `gdal.SetConfigOption("AWS_ACCESS_KEY_ID", ...)`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_ENDPOINT` (хост без схемы и без дефолтного порта!) и `AWS_VIRTUAL_HOSTING`. Воспроизводимый пример чтения и записи — `examples/gdal_s3_demo.py`.

### Служебные каталоги с маркером готовности (`.rdy`)

Для обмена «готовыми» результатами между процессами через S3 есть готовые пары `<name>/` + `<name>.rdy`:

```python
# Локально -> S3: загрузить все готовые пары из каталога
tool.upload_ready_dirs("data/ready", dst_prefix="results")

# S3 -> локально: забрать все готовые пары из префикса
tool.download_ready_dirs(src_prefix="results", local_root="data/ready")
```


## Примечания

* BBOX указывается в градусах WGS84 (долгота, широта).
* GDALScene автоматически перепроецирует bbox в проекцию фрагментов.
* Скачанные данные и продукты сохраняются в предопределённые директории:
  * `data/_download/` — скачанные фрагменты;
  * `data/_product/` — растровые продукты.
* Результаты обработки (склейки, индексы, маски) сохраняются в `data/<data_subdir>/` либо в S3 (`s3_subdir` / `s3_path`), где подкаталог задаёт пользователь. При выгрузке в S3 файлы сначала пишутся локально, затем переносятся и удаляются.
* Служебные файлы сохраняются рядом с результатом:
  * `_params.json` — полные параметры запроса и обработки;
  * `_metadata.txt` — CSV-подобный лог для всех сцен.
* Маски универсальны и могут быть созданы из любого источника (файл, массив, SCL).
* Маски могут сохраняться в S3: `Mask.save(s3_path=...)`. Для этого `s3tool` должен быть настроен (см. раздел «Настройка»).