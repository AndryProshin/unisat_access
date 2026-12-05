"""
Shared fixtures.

unisat_api.config raises at import time when the environment variables are
missing, so they are set here -- before anything from the package is
imported. Data directories point at a session temp dir, so tests never
write into the repository.
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
TESTS_DIR = Path(__file__).parent
FIXTURES_DIR = TESTS_DIR / "fixtures"

# Must be set before unisat_api.config is imported anywhere below.
os.environ.setdefault("METADATA_URL", "http://metadata.test:8085")
os.environ.setdefault("NGINX_URL", "http://nginx.test:8095/unisat_hrsat")
os.environ.setdefault("PRODUCT_BASE_URL", "http://product.test/smiswms")
os.environ.setdefault("UKEY", "test-ukey")
os.environ.setdefault("PRESETS_DIR", str(REPO_ROOT / "presets"))
_SESSION_DATA_DIR = Path(tempfile.mkdtemp(prefix="unisat_pytest_"))
os.environ.setdefault("UNISAT_DATA_DIR", str(_SESSION_DATA_DIR))

for path in (REPO_ROOT, TESTS_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from unisat_api import config                 # noqa: E402
from unisat_api.metadata import Metadata      # noqa: E402
from unisat_api.parameters import Parameters  # noqa: E402

from fakes import FakeServer                  # noqa: E402

# Valid query used by most tests (matches presets/collections/sentinel2_boa.json).
QUERY_PARAMS = {
    "dt_from": "2024-08-01 00:00:00",
    "dt": "2024-08-30 00:00:00",
    "bbox": [39, 54, 40, 55],
    "products": ["channel8_l2a", "channel4_l2a", "s2_scl"],
    "limit": 2,
    "max_cloudiness": 20,
}


def load_fixture(name: str):
    """Read a JSON fixture from tests/fixtures/."""
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="session", autouse=True)
def _remove_session_data_dir():
    yield
    shutil.rmtree(_SESSION_DATA_DIR, ignore_errors=True)


@pytest.fixture
def tmp_data(tmp_path, monkeypatch):
    """Redirect every data/ subdirectory used by the library to tmp_path."""
    data_dir = tmp_path / "data"
    download_dir = data_dir / "_download"
    products_dir = data_dir / "_product"
    for path in (data_dir, download_dir, products_dir):
        path.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(config, "DATA_DIR", data_dir)
    monkeypatch.setattr(config, "DOWNLOAD_DIR", download_dir)
    monkeypatch.setattr(config, "PRODUCTS_DIR", products_dir)
    return data_dir


@pytest.fixture
def api_payloads():
    """Canned server responses, keyed by the ?request= value."""
    return {
        "GetMetadataPars": load_fixture("schema.json"),
        "GetDeviceProductsInfo": load_fixture("products_info.json"),
        "GetMetadata": load_fixture("metadata.json"),
        "GetSeanceProducts": load_fixture("fragments.json"),
    }


@pytest.fixture
def fake_server(monkeypatch, api_payloads):
    """Replace requests.get with a local dispatcher."""
    server = FakeServer(api_payloads)
    monkeypatch.setattr("requests.get", server.get)
    return server


@pytest.fixture
def query_params():
    return copy.deepcopy(QUERY_PARAMS)


@pytest.fixture
def params_obj(fake_server, tmp_data, query_params):
    """Parameters built from the sentinel2_boa collection preset."""
    return Parameters(collection="sentinel2_boa", params=query_params)


@pytest.fixture
def metadata_obj(params_obj):
    return Metadata(params_obj)


@pytest.fixture
def scene_obj(metadata_obj):
    return metadata_obj[0]
