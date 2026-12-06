# clip_lansen_optse.py
"""
Заготовка: один продукт оперативного композита Landsat + Sentinel-2
(comp_lansen_optse) за декаду: склейка фрагментов и вырезка небольшой области.

Требует установленного GDAL.

Что поменять:
    PRODUCTS    - один продукт коллекции
    BBOX        - область поиска сцен
    CLIP_BBOX   - область вырезки, должна лежать внутри BBOX
    DT_FROM, DT - период (границы включительно)
    LIMIT       - сколько сцен обрабатывать
    DATA_SUBDIR - каталог результата внутри data/
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))

from unisat_api import Parameters, Metadata

try:
    from processing import GDALScene
except ImportError:
    GDALScene = None


# --------------------------------------------------------------- настройки

COLLECTION = "comp_lansen_optse"
PRODUCTS = ["comp_lansen_1dc_optse_red_v1"]
BBOX = [39.2, 54.1, 40.2, 55.1]
CLIP_BBOX = [39.7, 54.5, 39.9, 54.7]
DT_FROM = "2026-08-01 00:00:00"
DT = "2026-08-10 00:00:00"
LIMIT = 1
DATA_SUBDIR = "lansen_optse"


def main():
    if GDALScene is None:
        print("Нужен GDAL: без него склейка и вырезка не работают.")
        return

    print("=" * 60)
    print("ВЫРЕЗКА ОБЛАСТИ ИЗ ОПЕРАТИВНОГО КОМПОЗИТА")
    print("=" * 60)

    params = Parameters(collection=COLLECTION, params={
        "dt_from": DT_FROM,
        "dt": DT,
        "bbox": BBOX,
        "products": PRODUCTS,
        "limit": LIMIT,
    })

    archive = params.get("archive")
    print(f"Коллекция: {COLLECTION}")
    print(f"Архив:     {archive}")
    print(f"Поиск:     {BBOX}")
    print(f"Вырезка:   {CLIP_BBOX}")
    print(f"Период:    {DT_FROM} - {DT}")
    print(f"Продукты:  {PRODUCTS}")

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

    saved = []
    for i, scene in enumerate(scenes):
        print()
        print(f"Сцена {i} ({scene.dt}): склейка и вырезка...")
        result = GDALScene(scene).save_products(
            data_subdir=DATA_SUBDIR,
            products=PRODUCTS,
            bbox=CLIP_BBOX,
            qlook=True,
        )
        for product, path in result["files"].items():
            saved.append((product, path))

    print()
    print("=" * 60)
    print(f"Сохранено файлов: {len(saved)}")
    for product, path in saved:
        print(f"  {product}: {path}")
    print(f"Каталог: data/{DATA_SUBDIR}/")
    print("=" * 60)


if __name__ == "__main__":
    main()
