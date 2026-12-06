# clip_lansen_optse_s3.py

То же, что `clip_lansen_optse.py`, но результат уходит в S3, а не в `data/`.

## Чем отличается

Один аргумент вызова:

```python
GDALScene(scene).save_products(
    s3_subdir=S3_SUBDIR,      # вместо data_subdir
    ...
)
```

Файлы сначала пишутся локально в `data/s3/<S3_SUBDIR>/`, затем загружаются в бакет, после успешной загрузки локальные копии удаляются.

## Что нужно

- то же, что для `clip_lansen_optse.py`: `.env`, доступ к архиву `unisat_comp`, установленный GDAL;
- настройки S3 в `.env` рядом с `s3tool.py`: `S3TOOL_BUCKET`, `S3TOOL_BASE`, `AWS_ENDPOINT_URL`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_ADDRESSING_STYLE`.

## Запуск

```bash
python samples/plotnikov/clip_lansen_optse_s3.py
```

## Настройки

| Константа | По умолчанию | Смысл |
|---|---|---|
| `COLLECTION` | `comp_lansen_optse` | коллекция из `presets/collections` |
| `PRODUCTS` | один red-канал | продукты для склейки |
| `BBOX` | 1x1 градус, Рязань | область поиска сцен |
| `CLIP_BBOX` | 0.2x0.2 градуса | область вырезки, внутри `BBOX` |
| `DT_FROM`, `DT` | август 2026 | период, границы включительно |
| `LIMIT` | `1` | сколько сцен обрабатывать |
| `S3_SUBDIR` | `plotnikov/lansen_optse` | префикс в бакете |

## Результат

Ключи вида `<S3_SUBDIR>/<дата>_<продукт>.tif`, рядом `_qlook.png`, `_params.json`, `_metadata.txt`. Скрипт печатает список загруженных ключей и префикс.

## Важно: перезаписи нет

Если объекты с такими именами уже есть в префиксе, `upload_files` не загрузит ничего и вернёт `ALREADY_EXISTS`: скрипт упадёт с `StorageError`, а локальные файлы останутся в `data/s3/<S3_SUBDIR>/` для разбора. Для повторного запуска задайте новый `S3_SUBDIR`.

## Если не работает

- `StorageError: cannot connect to S3` — проверить S3-переменные в `.env` и доступность эндпоинта;
- `StorageError ... ALREADY_EXISTS` — сменить `S3_SUBDIR`;
- `Нужен GDAL` — установить GDAL (см. README проекта);
- `Найдено сцен: 0` — расширить период или область.
