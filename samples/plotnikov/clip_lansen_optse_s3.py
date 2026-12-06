# clip_lansen_optse_s3.py
"""
Заготовка: то же, что clip_lansen_optse.py, но результат уходит в S3.

Требует установленного GDAL и настроенного S3 (.env рядом с s3tool.py).

Что поменять:
    PRODUCTS    - один продукт коллекции
    BBOX        - область поиска сцен
    CLIP_BBOX   - область вырезки, должна лежать внутри BBOX
    DT_FROM, DT - период (границы включительно)
    LIMIT       - сколько сцен обрабатывать
    S3_SUBDIR   - префикс в бакете; перезаписи нет, для повторного
                  запуска задайте новый префикс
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
S3_SUBDIR = "plotnikov/lansen_optse"


def main():
    if GDALScene is None:
        print("Нужен GDAL: без него склейка и вырезка не работают.")
        return

    print("=" * 60)
    print("ВЫРЕЗКА ОБЛАСТИ, РЕЗУЛЬТАТ В S3")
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
    print(f"Куда:      S3, префикс {S3_SUBDIR}")

    metadata = Metadata(params)
    print()
    print(f"Найдено сцен: {len(metadata)}")
    if len(metadata) == 0:
        print("Сцен не найдено: расширь период или область.")
        return

    scenes = list(metadata)
    for i, scene in enumerate(scenes):
        print(f"  {i}: {scene.dt} - {scene.satellite} - {scene.device}")

    uploaded = []
    for i, scene in enumerate(scenes):
        print()
        print(f"Сцена {i} ({scene.dt}): склейка, вырезка и выгрузка...")
        result = GDALScene(scene).save_products(
            s3_subdir=S3_SUBDIR,
            products=PRODUCTS,
            bbox=CLIP_BBOX,
            qlook=True,
        )
        for product, key in result["files"].items():
            uploaded.append((product, key))

    print()
    print("=" * 60)
    print(f"Загружено файлов: {len(uploaded)}")
    for product, key in uploaded:
        print(f"  {product}: {key}")
    print(f"Префикс в бакете: {S3_SUBDIR}/")
    print("=" * 60)
    print("Если объекты уже есть, загрузка не выполнится: задайте новый S3_SUBDIR.")


if __name__ == "__main__":
    main()
