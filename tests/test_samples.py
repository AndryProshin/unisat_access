"""Samples must keep working: they are copied by users, not read by developers."""

import importlib.util
from pathlib import Path

import pytest

# The scene fixtures contain a virtual product (v_color); the warning about it
# belongs to the library tests, not to the samples.
pytestmark = pytest.mark.filterwarnings("ignore:Virtual products skipped")

ROOT = Path(__file__).resolve().parents[1]


def load_sample(name: str):
    """Import a sample script as a module (they are not packages)."""
    path = ROOT / "samples" / "plotnikov" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"sample_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_download_lansen_optse_sample_runs(fake_server, tmp_data, monkeypatch, capsys):
    # Runs end-to-end against the fake server (Sentinel-2 fixtures).
    sample = load_sample("download_lansen_optse")
    monkeypatch.setattr(sample, "COLLECTION", "sentinel2_boa")
    monkeypatch.setattr(sample, "PRODUCTS", ["channel8_l2a"])

    sample.main()

    printed = capsys.readouterr().out
    assert "Архив:" in printed
    assert "Найдено сцен: 2" in printed
    assert "Скачано файлов: 24" in printed

    download_dir = tmp_data / "_download" / sample.DOWNLOAD_SUBDIR
    assert len(list(download_dir.glob("*.tif"))) == 24


def test_lansen_optse_sample_constants():
    sample = load_sample("download_lansen_optse")

    assert sample.COLLECTION == "comp_lansen_optse"
    assert sample.PRODUCTS == ["comp_lansen_1dc_optse_red_v1"]
    assert sample.BBOX == [39.2, 54.1, 40.2, 55.1]
    assert len(sample.DT_FROM) == 19
    assert len(sample.DT) == 19
    assert sample.DT_FROM < sample.DT


def test_clip_lansen_optse_sample_runs(fake_server, tmp_data, monkeypatch, capsys):
    # GDALScene is replaced by a stub: the fixtures have no real rasters.
    sample = load_sample("clip_lansen_optse")
    monkeypatch.setattr(sample, "COLLECTION", "sentinel2_boa")
    monkeypatch.setattr(sample, "PRODUCTS", ["channel8_l2a"])

    calls = []

    class FakeGDALScene:
        def __init__(self, scene):
            self.scene = scene

        def save_products(self, **kwargs):
            calls.append(kwargs)
            return {"output_dir": "fake", "files": {"channel8_l2a": "fake.tif"}, "qlook_files": {}}

    monkeypatch.setattr(sample, "GDALScene", FakeGDALScene)

    sample.main()

    printed = capsys.readouterr().out
    assert "Найдено сцен: 2" in printed
    assert "Сохранено файлов: 2" in printed
    assert len(calls) == 2
    assert calls[0]["bbox"] == sample.CLIP_BBOX
    assert calls[0]["products"] == ["channel8_l2a"]
    assert calls[0]["qlook"] is True


def test_clip_lansen_optse_constants():
    sample = load_sample("clip_lansen_optse")

    assert sample.COLLECTION == "comp_lansen_optse"
    assert sample.PRODUCTS == ["comp_lansen_1dc_optse_red_v1"]
    assert sample.BBOX == [39.2, 54.1, 40.2, 55.1]
    # the clip area must lie inside the search area
    assert sample.BBOX[0] <= sample.CLIP_BBOX[0]
    assert sample.BBOX[1] <= sample.CLIP_BBOX[1]
    assert sample.CLIP_BBOX[2] <= sample.BBOX[2]
    assert sample.CLIP_BBOX[3] <= sample.BBOX[3]


def test_clip_lansen_optse_s3_sample_uploads_to_s3(fake_server, tmp_data, monkeypatch, capsys):
    sample = load_sample("clip_lansen_optse_s3")
    monkeypatch.setattr(sample, "COLLECTION", "sentinel2_boa")
    monkeypatch.setattr(sample, "PRODUCTS", ["channel8_l2a"])

    calls = []

    class FakeGDALScene:
        def __init__(self, scene):
            self.scene = scene

        def save_products(self, **kwargs):
            calls.append(kwargs)
            key = sample.S3_SUBDIR + "/channel8_l2a.tif"
            return {"output_dir": sample.S3_SUBDIR, "files": {"channel8_l2a": key}, "qlook_files": {}, "s3": True}

    monkeypatch.setattr(sample, "GDALScene", FakeGDALScene)

    sample.main()

    printed = capsys.readouterr().out
    assert "Найдено сцен: 2" in printed
    assert "Загружено файлов: 2" in printed
    assert len(calls) == 2
    assert calls[0]["s3_subdir"] == sample.S3_SUBDIR
    assert "data_subdir" not in calls[0]
