# download_fragments.py
"""
Заготовка: скачивание исходных фрагментов оперативного композита
Landsat + Sentinel-2 (коллекция comp_lansen_optse).

Что поменять (и только это):
    COLLECTION       — имя коллекции из presets/collections/
    BBOX             — [долгота_мин, широта_мин, долгота_макс, широта_макс]
    DT_FROM, DT      — период (границы включительно)
    LIMIT            — сколько сцен обрабатывать
    DOWNLOAD_SUBDIR  — подкаталог внутри data/_download/

Запуск из корня проекта:
    python samples/plotnikov/download_fragments.py

Требуется .env с METADATA_URL, NGINX_URL, PRODUCT_BASE_URL, UKEY.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))

from unisat_api import Parameters, Metadata  # noqa: E402


# --------------------------------------------------------------- настройки

COLLECTION = "comp_lansen_optse"
PRODUCTS = None                      # None = продукты из пресета коллекции
BBOX = [54.5, 52.0, 57.5, 55.0]      # 3x3 градуса вокруг Стерлитамака
DT_FROM = "2026-08-01 00:00:00"
DT = "2026-08-10 00:00:00"
LIMIT = 1                            # начни с одной сцены, потом увеличивай
DOWNLOAD_SUBDIR = "plotnikov_optse"


def main():
    print("=" * 60)
    print("СКАЧИВАНИЕ ФРАГМЕНТОВ")
    print("=" * 60)

    # 1. Параметры запроса: значения проверяются по схеме сервера,
    #    продукты (blue, green, red, nir) подставляются из пресета.
    query = {
        "dt_from": DT_FROM,
        "dt": DT,
        "bbox": BBOX,
        "limit": LIMIT,
    }
    if PRODUCTS is not None:
        query["products"] = PRODUCTS

    params = Parameters(collection=COLLECTION, params=query)

    print(f"Коллекция: {COLLECTION}")
    print(f"Область:   {BBOX}")
    print(f"Период:    {DT_FROM} - {DT}")
    print(f"Продукты:  {params.get('products')}")

    # 2. Поиск сцен
    metadata = Metadata(params)
    print(f"\nНайдено сцен: {len(metadata)}")
    if len(metadata) == 0:
        print("Сцен не найдено: расширь период или область.")
        return

    scenes = list(metadata)
    for i, scene in enumerate(scenes):
        print(f"  {i}: {scene.dt} | {scene.satellite} | {scene.device} | {scene.station}")

    # 3. Скачивание фрагментов в плоскую структуру: все файлы в один каталог
    total_files = 0
    for i, scene in enumerate(scenes):
        print(f"\nСцена {i} ({scene.dt}): скачивание фрагментов...")
        result = scene.download(download_subdir=DOWNLOAD_SUBDIR, flat=True)
        if result:
            total_files += len(result["files"])

    print("\n" + "=" * 60)
    print(f"Скачано файлов: {total_files}")
    print(f"Каталог:        data/_download/{DOWNLOAD_SUBDIR}")
    print(f"Лог:            data/_download/{DOWNLOAD_SUBDIR}/_metadata.txt")
    print("=" * 60)


if __name__ == "__main__":
    main()
