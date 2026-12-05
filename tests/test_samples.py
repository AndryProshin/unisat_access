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


def test_download_fragments_sample_runs(fake_server, tmp_data, monkeypatch, capsys):
    """
    The sample is checked against the fake server with the Sentinel-2
    collection, because the fixtures describe Sentinel-2 scenes.
    """
    sample = load_sample("download_fragments")
    monkeypatch.setattr(sample, "COLLECTION", "sentinel2_boa")
    # the composite preset ships its products, sentinel2_boa does not
    monkeypatch.setattr(sample, "PRODUCTS", ["channel8_l2a", "channel4_l2a", "s2_scl"])

    sample.main()

    printed = capsys.readouterr().out
    assert "Найдено сцен: 2" in printed
    assert "Скачано файлов: 24" in printed  # 2 scenes x 4 fragments x 3 products

    download_dir = tmp_data / "_download" / sample.DOWNLOAD_SUBDIR
    assert (download_dir / "_metadata.txt").is_file()
    assert (download_dir / "_params.json").is_file()
    assert len(list(download_dir.glob("*.tif"))) == 24


def test_sample_constants_point_to_the_composite_collection():
    sample = load_sample("download_fragments")

    assert sample.COLLECTION == "comp_lansen_optse"
    assert sample.PRODUCTS is None, "the composite preset already lists its products"
    assert len(sample.BBOX) == 4
    assert sample.BBOX[0] < sample.BBOX[2] and sample.BBOX[1] < sample.BBOX[3]
    assert sample.DT_FROM < sample.DT
