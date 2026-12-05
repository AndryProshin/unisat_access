"""read_raster: NoData propagation and the bbox/out_size branch."""

import numpy as np
import pytest

gdal = pytest.importorskip("osgeo.gdal")
from osgeo import osr  # noqa: E402

from processing.gdal.utils import read_raster  # noqa: E402

pytestmark = pytest.mark.gdal


def make_tif(path, values, no_data=None, pixel_size=10.0):
    """Write a single-band float32 GeoTIFF with an optional NoData value."""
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


@pytest.fixture
def raster_with_nodata(tmp_path):
    values = np.full((6, 6), 100.0)
    values[5, :] = 0.0
    return make_tif(tmp_path / "with_nodata.tif", values, no_data=0.0)


def test_read_raster_reports_declared_no_data(raster_with_nodata):
    info = read_raster(str(raster_with_nodata))

    assert info["no_data"] == 0.0
    assert info["array"].shape == (6, 6)
    assert (info["array"][5, :] == 0).all()


def test_read_raster_without_no_data_returns_none(tmp_path):
    path = make_tif(tmp_path / "no_nodata.tif", np.full((3, 3), 42.0))

    assert read_raster(str(path))["no_data"] is None


def test_read_raster_crops_and_resizes(raster_with_nodata):
    """bbox/out_size used to fail: projWin is a gdal.Translate option."""
    info = read_raster(str(raster_with_nodata), bbox=[0, -60, 60, 0], out_size=(3, 3))

    assert info["array"].shape == (3, 3)
    assert info["no_data"] == 0.0
