"""Index calculation: NoData handling and band grid alignment."""

import numpy as np
import pytest

pytest.importorskip("osgeo.gdal")
from osgeo import gdal, osr  # noqa: E402

from unisat_api import config  # noqa: E402
from processing.gdal.scene import GDALScene  # noqa: E402
from processing.indices.base import IndexCalculator, SpectralIndex  # noqa: E402
from processing.indices import compute_ndmi  # noqa: E402
from processing.indices.sentinel2 import Sentinel2Indices  # noqa: E402

from fakes import DummyScene  # noqa: E402

pytestmark = pytest.mark.gdal


def write_tif(path, values, no_data=0.0, pixel_size=10.0):
    """Write a single-band float32 GeoTIFF with a NoData value."""
    array = np.asarray(values, dtype=np.float32)

    srs = osr.SpatialReference()
    srs.ImportFromEPSG(32637)

    ds = gdal.GetDriverByName("GTiff").Create(
        str(path), array.shape[1], array.shape[0], 1, gdal.GDT_Float32
    )
    ds.SetGeoTransform((0.0, pixel_size, 0.0, 0.0, 0.0, -pixel_size))
    ds.SetProjection(srs.ExportToWkt())

    band = ds.GetRasterBand(1)
    band.WriteArray(array)
    if no_data is not None:
        band.SetNoDataValue(no_data)
    ds = None
    return path


AREA_M = 60.0  # the stub covers a 60 x 60 m square
NATIVE_RESOLUTION = {
    "channel8_l2a": 10.0,
    "channel4_l2a": 10.0,
    "channel11_l2a": 20.0,
    "channel12_l2a": 20.0,
}
DN_VALUES = {
    "channel8_l2a": 100.0,
    "channel4_l2a": 300.0,
    "channel11_l2a": 300.0,
    "channel12_l2a": 300.0,
}


def write_block(path, value, pixel_size):
    """Raster for AREA_M x AREA_M meters, NoData (0) in the last row."""
    size = int(round(AREA_M / pixel_size))
    array = np.full((size, size), value, dtype=np.float32)
    array[-1, :] = 0.0
    return write_tif(path, array, pixel_size=pixel_size)


@pytest.fixture
def stubbed_products(tmp_path, tmp_data, monkeypatch):
    """
    Replace GDALScene.save_products with a stub that emulates native
    resolution and resampling on a 60 x 60 m area: 10 m -> 6x6 pixels,
    20 m -> 3x3 pixels.

    Every product has NoData (0) in its last row, so that share of pixels
    must stay "no data" after the index is computed.
    """
    def fake_save_products(self, data_subdir=None, s3_subdir=None, products=None,
                           bbox=None, resample_to=None, resample_method="nearest",
                           qlook=False):
        if isinstance(resample_to, str):
            resolutions = [NATIVE_RESOLUTION[product] for product in products]
            target = min(resolutions) if resample_to == "highest" else max(resolutions)
        elif isinstance(resample_to, (int, float)):
            target = float(resample_to)
        else:
            target = None

        out_dir = config.DATA_DIR / data_subdir
        out_dir.mkdir(parents=True, exist_ok=True)
        files = {}
        for product in products:
            pixel_size = target if target is not None else NATIVE_RESOLUTION[product]
            dst = out_dir / f"{product}_{pixel_size:g}m.tif"
            write_block(dst, DN_VALUES[product], pixel_size)
            files[product] = str(dst)
        return {"output_dir": str(out_dir), "files": files, "qlook_files": {}}

    monkeypatch.setattr(GDALScene, "save_products", fake_save_products)
    monkeypatch.setattr(DummyScene, "resolutions", NATIVE_RESOLUTION)
    return NATIVE_RESOLUTION


def test_nodata_becomes_nan_not_reflectance(stubbed_products):
    calc = IndexCalculator(DummyScene())

    band_data, _, _ = calc._load_bands(
        {"nir": "channel8_l2a", "red": "channel4_l2a"},
        None, None, "nearest", "nodata_check", keep_tmp=True,
    )
    nir = band_data["nir"]

    assert np.isnan(nir[5, :]).all(), "nodata must not be turned into data"
    assert nir[0, 0] == pytest.approx((100 - 1000) / 10000)


def test_compute_writes_no_data_marker_and_clean_statistics(stubbed_products):
    calc = IndexCalculator(DummyScene())

    result = calc.compute(Sentinel2Indices.NDVI, "nodata_check", keep_tmp=True)

    ds = gdal.Open(result["file"])
    band = ds.GetRasterBand(1)
    array = band.ReadAsArray()
    no_data = band.GetNoDataValue()
    ds = None

    assert no_data == -9999
    assert (array[5, :] == -9999).all()
    # (-0.09 - (-0.07)) / (-0.09 + (-0.07)) = 0.125 -> 1250
    assert array[0, 0] == pytest.approx(1250.0, abs=1e-2)
    assert result["statistics"]["min"] == pytest.approx(1250.0, abs=1e-2)


def test_mixed_resolution_bands_require_explicit_resampling(stubbed_products):
    """10 m NIR and 20 m SWIR cannot be combined without choosing a grid."""
    index = SpectralIndex(
        name="NDMI",
        expression="(nir - swir) / (nir + swir)",
        bands={"nir": "channel8_l2a", "swir": "channel11_l2a"},
        scale=10000,
        output_range=(-10000, 10000),
    )

    with pytest.raises(ValueError, match="resample_to"):
        IndexCalculator(DummyScene()).compute(index, "mixed_resolution", keep_tmp=True)


def test_compute_ndmi_defaults_to_lowest_resolution(stubbed_products, tmp_data):
    """NDMI mixes 10 m and 20 m bands: the default keeps the measured 20 m."""
    result = compute_ndmi(DummyScene(), "ndmi_default", keep_tmp=True)

    ds = gdal.Open(result["file"])
    array = ds.GetRasterBand(1).ReadAsArray()
    ds = None

    assert array.shape == (3, 3), "expected the coarser (20 m) grid, no upsampling"
    assert array[-1, :].tolist() == [-9999.0] * 3
    assert array[0, 0] == pytest.approx(1250.0, abs=1e-2)


def test_index_helpers_are_exported_with_resampling():
    import inspect

    import processing.indices as indices

    for name in ("compute_ndvi", "compute_evi", "compute_ndwi",
                 "compute_savi", "compute_ndmi", "compute_nbr"):
        helper = getattr(indices, name)
        assert callable(helper)
        assert "resample_to" in inspect.signature(helper).parameters
