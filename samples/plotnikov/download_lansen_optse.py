# download_lansen_optse.py
"""
Заготовка: один продукт оперативного композита Landsat + Sentinel-2
(коллекция comp_lansen_optse) за декаду, фрагменты в плоскую структуру.

Что поменять (и только это):
    PRODUCTS         - один продукт коллекции
    BBOX             - [долгота_мин, широта_мин, долгота_макс, широта_макс]
    DT_FROM, DT      - период (границы включительно)
    LIMIT            - сколько сцен обрабатывать
    DOWNLOAD_SUBDIR  - подкаталог внутри data/_download/

Запуск из корня проекта:
    python samples/plotnikov/download_lansen_optse.py

Требуется .env с METADATA_URL, NGINX_URL, PRODUCT_BASE_URL, UKEY.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))

from unisat_api import Parameters, Metadata  # noqa: E402


# --------------------------------------------------------------- настройки

COLLECTION = "comp_lansen_optse"
PRODUCTS = ["comp_lansen_1dc_optse_red_v1"]   # None = все продукты из пресета
BBOX = [39.2, 54.1, 40.2, 55.1]
DT_FROM = "2026-08-01 00:00:00"
DT = "2026-08-20 00:00:00"
LIMIT = 5
DOWNLOAD_SUBDIR = "lansen_optse"


def main():
    print("=" * 60)
    print("ОПЕРАТИВНЫЙ КОМПОЗИТ Landsat + Sentinel-2")
    print("=" * 60)

    params = Parameters(collection=COLLECTION, params={
        "dt_from": DT_FROM,
        "dt": DT,
        "bbox": BBOX,
        "products": PRODUCTS,
        "limit": LIMIT,
    })

    print(f"Коллекция: {COLLECTION}")
    archive = params.get("archive")
    print(f"Архив:     {archive}")
    print(f"Область:   {BBOX}")
    print(f"Период:    {DT_FROM} - {DT}")
    products = params.get("products")
    print(f"Продукты:  {products}")

    # 2. Поиск сцен
    metadata = Metadata(params)
    print()
    print(f"Найдено сцен: {len(metadata)}")
    if len(metadata) == 0:
        print("Сцен не найдено: расширь период или область.")
        return

    scenes = list(metadata)
    for i, scene in enumerate(scenes):
        print(f"  {i}: {scene.dt} - {scene.satellite} - {scene.device}")
        print(f"      база файлов: {scene.http_base}")

    # 3. Скачивание фрагментов в плоскую структуру
    total_files = 0
    for i, scene in enumerate(scenes):
        print()
        print(f"Сцена {i} ({scene.dt}): скачивание фрагментов...")
        result = scene.download(download_subdir=DOWNLOAD_SUBDIR, flat=True)
        if result:
            total_files += len(result["files"])

    print()
    print("=" * 60)
    print(f"Скачано файлов: {total_files}")
    print(f"Каталог:        data/_download/{DOWNLOAD_SUBDIR}")
    print(f"Лог:            data/_download/{DOWNLOAD_SUBDIR}/_metadata.txt")
    print("=" * 60)


if __name__ == "__main__":
    main()
