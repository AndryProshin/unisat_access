"""Offline tests for the GDAL /vsis3/ helpers in s3tool.

No network: only pure path/endpoint logic and (when GDAL is present) the
config-option mapping are checked. Live /vsis3/ access is exercised by
examples/gdal_s3_demo.py with a real .env.
"""

import pytest

from s3tool import (
    S3ToolError,
    configure_gdal_s3,
    gdal_vsi_path,
    s3_endpoint_host,
)


# -- endpoint normalization (no GDAL needed) --------------------------------

@pytest.mark.parametrize(
    "endpoint, expected",
    [
        ("http://host:80", ("host", "http")),
        ("http://host:80/", ("host", "http")),
        ("https://host:443/", ("host", "https")),
        ("http://host", ("host", "http")),
        ("http://host:8080", ("host:8080", "http")),
        ("https://host:8443", ("host:8443", "https")),
        ("host:9000", ("host:9000", "http")),   # no scheme -> http
        ("HTTPS://host:443", ("host", "https")),
    ],
)
def test_s3_endpoint_host_normalizes(endpoint, expected):
    assert s3_endpoint_host(endpoint) == expected


# -- vsi path composition (no GDAL needed) ----------------------------------

def test_gdal_vsi_path_uses_env(monkeypatch):
    monkeypatch.setenv("S3TOOL_BUCKET", "bkt")
    monkeypatch.setenv("S3TOOL_BASE", "base")
    assert gdal_vsi_path("a/b.tif") == "/vsis3/bkt/base/a/b.tif"
    # leading slashes on the key are ignored
    assert gdal_vsi_path("/a/b.tif") == "/vsis3/bkt/base/a/b.tif"


def test_gdal_vsi_path_without_base(monkeypatch):
    monkeypatch.setenv("S3TOOL_BUCKET", "bkt")
    monkeypatch.setenv("S3TOOL_BASE", "")
    assert gdal_vsi_path("a.tif") == "/vsis3/bkt/a.tif"


def test_gdal_vsi_path_explicit_args():
    assert gdal_vsi_path("k.tif", bucket="b2", base="/p/") == "/vsis3/b2/p/k.tif"


def test_gdal_vsi_path_requires_bucket(monkeypatch):
    monkeypatch.delenv("S3TOOL_BUCKET", raising=False)
    with pytest.raises(S3ToolError):
        gdal_vsi_path("a.tif", base="p")


# -- config-option mapping (needs GDAL) -------------------------------------

@pytest.mark.gdal
def test_configure_gdal_s3_sets_options(tmp_path, monkeypatch):
    gdal = pytest.importorskip("osgeo.gdal")

    monkeypatch.setenv("S3TOOL_BUCKET", "bkt")
    monkeypatch.setenv("S3TOOL_BASE", "base")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIA_TEST")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "SECRET_TEST")
    monkeypatch.setenv("AWS_ENDPOINT_URL", "http://s3.local:80")
    monkeypatch.setenv("AWS_S3_ADDRESSING_STYLE", "path")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.delenv("AWS_REGION", raising=False)

    # Empty .env on disk; values come from the monkeypatched environment
    # (load_dotenv does not override already-set variables).
    env_file = tmp_path / ".env"
    env_file.write_text("", encoding="utf-8")

    cfg = configure_gdal_s3(env_file=str(env_file))

    assert cfg == {"bucket": "bkt", "base": "base"}
    # default :80 must be stripped, or SigV4 breaks behind Ceph/proxy
    assert gdal.GetConfigOption("AWS_S3_ENDPOINT") == "s3.local"
    assert gdal.GetConfigOption("AWS_HTTPS") == "NO"
    assert gdal.GetConfigOption("AWS_VIRTUAL_HOSTING") == "FALSE"
    assert gdal.GetConfigOption("AWS_ACCESS_KEY_ID") == "AKIA_TEST"
    assert gdal.GetConfigOption("AWS_SECRET_ACCESS_KEY") == "SECRET_TEST"
    assert gdal.GetConfigOption("AWS_REQUEST_PAYLOAD_SIGNED") == "YES"
    assert gdal.GetConfigOption("CPL_DEBUG") == "OFF"


@pytest.mark.gdal
def test_configure_gdal_s3_requires_credentials(tmp_path, monkeypatch):
    pytest.importorskip("osgeo.gdal")

    monkeypatch.setenv("S3TOOL_BUCKET", "bkt")
    monkeypatch.setenv("S3TOOL_BASE", "")
    monkeypatch.delenv("AWS_ACCESS_KEY_ID", raising=False)
    monkeypatch.delenv("AWS_SECRET_ACCESS_KEY", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text("", encoding="utf-8")

    with pytest.raises(S3ToolError):
        configure_gdal_s3(env_file=str(env_file))
