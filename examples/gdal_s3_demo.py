# gdal_s3_demo.py
"""
Read and write GeoTIFF directly in S3 with GDAL's /vsis3/ driver.

Reuses the same .env as s3tool.py (S3TOOL_BUCKET, S3TOOL_BASE, AWS_*), so
no data has to be downloaded first: GDAL streams the object over HTTP.

Steps:
  1. configure_gdal_s3()  -- apply /vsis3/ credentials and endpoint.
  2. Write a tiny GeoTIFF to /vsis3/..., read it back, compare arrays.
  3. Read the same object directly with gdal.Open(gdal_vsi_path(key)).

Usage:
  python examples/gdal_s3_demo.py                 # key gdal_s3_demo/demo.tif
  python examples/gdal_s3_demo.py --key my/k.tif
  python examples/gdal_s3_demo.py --debug         # GDAL/curl verbose logs
  python examples/gdal_s3_demo.py --keep          # leave the object in S3
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
from osgeo import gdal, osr

from s3tool import (
    S3Tool,
    S3ToolError,
    configure_gdal_s3,
    gdal_vsi_path,
)


DEFAULT_KEY = "gdal_s3_demo/demo.tif"


def write_test_tif(vsi_path: str) -> np.ndarray:
    """Write a tiny 4x4 float32 GeoTIFF to /vsis3/."""
    drv = gdal.GetDriverByName("GTiff")
    ds = drv.Create(vsi_path, 4, 4, 1, gdal.GDT_Float32,
                    options=["COMPRESS=LZW", "TILED=YES"])
    if ds is None:
        raise RuntimeError(f"cannot create {vsi_path}")

    ds.SetGeoTransform((0.0, 1.0, 0.0, 0.0, 0.0, -1.0))
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(4326)
    ds.SetProjection(srs.ExportToWkt())

    arr = np.arange(16, dtype=np.float32).reshape(4, 4)
    ds.GetRasterBand(1).WriteArray(arr)
    ds = None  # closing flushes the PUT request
    return arr


def read_tif(vsi_path: str) -> np.ndarray:
    """Read band 1 from a /vsis3/ GeoTIFF and return the array."""
    ds = gdal.Open(vsi_path)
    if ds is None:
        raise RuntimeError(f"cannot open {vsi_path} for reading")
    arr = ds.GetRasterBand(1).ReadAsArray()
    ds = None
    return arr


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Read/write GeoTIFF in S3 via GDAL /vsis3/.")
    parser.add_argument("--key", default=DEFAULT_KEY,
                        help=f"object key inside the bucket (default: {DEFAULT_KEY})")
    parser.add_argument("--debug", action="store_true",
                        help="enable GDAL/curl verbose logs")
    parser.add_argument("--keep", action="store_true",
                        help="keep the test object in S3 after the run")
    args = parser.parse_args(argv)

    gdal.UseExceptions()

    try:
        cfg = configure_gdal_s3(debug=args.debug)
    except S3ToolError as e:
        print(f"ERROR: {e}")
        return 1

    key = args.key.lstrip("/")
    vsi_path = gdal_vsi_path(key)

    print(f"bucket:   {cfg['bucket']}")
    print(f"base:     {cfg['base']!r}")
    print(f"vsi path: {vsi_path}")
    print()

    print("1. Writing test GeoTIFF to S3...")
    try:
        written = write_test_tif(vsi_path)
    except Exception as e:  # noqa: BLE001 - report any GDAL/transport error
        print(f"   FAILED: {e}")
        return 1
    print("   OK")

    print("2. Reading it back from S3...")
    try:
        read = read_tif(vsi_path)
    except Exception as e:  # noqa: BLE001
        print(f"   FAILED: {e}")
        return 1

    if np.array_equal(written, read):
        print("   OK, arrays match")
    else:
        print("   MISMATCH")
        print("   written:", written)
        print("   read:   ", read)
        return 1

    print("3. Reading the same object directly with gdal.Open(/vsis3/)...")
    ds = gdal.Open(vsi_path)
    if ds is None:
        print("   FAILED: cannot open")
        return 1
    print(f"   OK: {ds.RasterXSize} x {ds.RasterYSize}, "
          f"band type {gdal.GetDataTypeName(ds.GetRasterBand(1).DataType)}")
    ds = None

    if args.keep:
        print(f"4. Leaving object in bucket: {key}")
    else:
        print("4. Removing the test object...")
        try:
            tool = S3Tool(raise_on_fatal=True)
            if tool.remove_file(key):
                print("   removed")
            else:
                print(f"   WARNING: cleanup failed "
                      f"[{tool.get_error_code()}] {tool.get_error_message()}")
        except S3ToolError as e:
            print(f"   WARNING: cleanup skipped: {e}")

    print()
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
