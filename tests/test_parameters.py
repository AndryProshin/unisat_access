"""Parameters: presets, overrides, validation and schema handling."""

import copy
import json

import pytest

from unisat_api import config
from unisat_api.exceptions import ParameterError
from unisat_api.metadata import Metadata
from unisat_api.parameters import Parameters


@pytest.fixture
def make_params(fake_server, tmp_data, query_params):
    """Build Parameters from the sentinel2_boa collection with overrides."""

    def _make(**overrides):
        params = copy.deepcopy(query_params)
        params.update(overrides)
        return Parameters(collection="sentinel2_boa", params=params)

    return _make


# ---------------------------------------------------------------- presets

def test_collection_preset_values_are_merged(params_obj):
    assert params_obj.get("devices") == ["MSI_BOA"]
    assert params_obj.get("stations") == ["ESA"]
    assert params_obj.get("satellites") == ["SENTINEL-2A", "SENTINEL-2B", "SENTINEL-2C"]
    # values from the query win over the preset defaults
    assert params_obj.get("limit") == 2
    assert params_obj.get("bbox") == [39, 54, 40, 55]


def test_null_preset_values_are_dropped(params_obj):
    """The collection has products/bbox/dt = null; they must not appear as None."""
    for key in ("products", "bbox", "dt"):
        assert params_obj.to_dict()[key] is not None


def test_list_presets_lists_both_kinds():
    presets = Parameters.list_presets()

    assert "sentinel2_boa" in presets["collections"]
    assert "example" in presets["user_presets"]


def test_save_and_reload_user_preset(make_params, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "USER_PRESETS_DIR", tmp_path / "user_presets")

    params = make_params(limit=7)
    params.save("my_test_preset")

    saved_file = tmp_path / "user_presets" / "my_test_preset.json"
    saved = json.loads(saved_file.read_text(encoding="utf-8"))
    assert saved["limit"] == 7
    assert "_valid" in saved, "allowed values must travel with the preset"

    restored = Parameters(user_preset="my_test_preset")
    assert restored.get("limit") == 7
    assert restored.get("bbox") == params.get("bbox")


def test_missing_preset_raises(make_params, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "USER_PRESETS_DIR", tmp_path)

    with pytest.raises(FileNotFoundError):
        Parameters(user_preset="definitely_absent")


# ------------------------------------------------------------- validation

def test_invalid_product_raises_parameter_error(make_params):
    with pytest.raises(ParameterError, match="not allowed"):
        make_params(products=["no_such_product"])


def test_missing_required_parameter_raises_parameter_error(fake_server, tmp_data):
    with pytest.raises(ParameterError, match="bbox"):
        # bbox is required but absent from the collection preset
        Parameters(
            collection="sentinel2_boa",
            params={
                "dt_from": "2024-08-01 00:00:00",
                "dt": "2024-08-30 00:00:00",
                "products": ["channel8_l2a"],
            },
        )


def test_wrong_type_raises_parameter_error(make_params):
    with pytest.raises(ParameterError, match="BBOX"):
        make_params(bbox="39,54,40,55")


# --------------------------------------------------------- dict behaviour

def test_dict_like_access(params_obj):
    assert "limit" in params_obj
    assert params_obj.get("limit") == 2
    assert params_obj.get("absent", "fallback") == "fallback"

    params_obj.set("limit", 5)
    assert params_obj["limit"] == 5
    assert "limit" in params_obj.keys()

    with pytest.raises(KeyError):
        params_obj["absent"]


def test_to_dict_returns_a_copy(params_obj):
    snapshot = params_obj.to_dict()
    snapshot["limit"] = 999

    assert params_obj.get("limit") == 2


def test_required_params_come_from_schema(params_obj):
    assert params_obj.get_required_params() == [
        "dt", "dt_from", "products", "bbox", "devices"
    ]


def test_parameters_description_marks_required(params_obj):
    text = params_obj.get_parameters_description()

    assert "* dt" in text
    assert "bounding box" in text
    assert "products" in text


def test_products_info_is_cached_per_device(params_obj):
    info = params_obj.get_products_info()

    assert set(info) == {"MSI_BOA"}
    assert "8" in info["MSI_BOA"]["bands"]
    assert info["MSI_BOA"]["bands"]["11"]["resolution"] == 20


def test_schema_is_fetched_once(make_params, fake_server, monkeypatch):
    monkeypatch.setattr(Parameters, "_schema", None)

    make_params()
    make_params()

    assert fake_server.count("GetMetadataPars") == 1


# ------------------------------------------- Landsat + Sentinel-2 composites

LAN_SEN_BANDS = ("blue", "green", "red", "nir")

LAN_SEN_COLLECTIONS = [
    ("comp_lansen_optse", "optse"),
    ("comp_lansen_hitse", "hitse"),
]


@pytest.mark.parametrize("collection,mode", LAN_SEN_COLLECTIONS)
def test_lansen_composite_products_are_preset_by_default(fake_server, tmp_data,
                                                         collection, mode):
    """All four bands are on by default: no need to pass products at all."""
    params = Parameters(collection=collection, params={
        "dt_from": "2024-08-01 00:00:00",
        "dt": "2024-08-30 00:00:00",
        "bbox": [39, 54, 40, 55],
    })

    expected = [f"comp_lansen_1dc_{mode}_{band}_v1" for band in LAN_SEN_BANDS]

    assert params.get("satellites") == ["LAN_SEN"]
    assert params.get("devices") == ["LAN_SEN"]
    assert params.get("stations") == ["SMIS"]
    assert params.get("limit") == 10
    assert params.get("products") == expected


@pytest.mark.parametrize("collection,mode", LAN_SEN_COLLECTIONS)
def test_lansen_composite_products_can_be_narrowed(fake_server, tmp_data,
                                                   collection, mode):
    """The preset list can be replaced by any subset of the allowed products."""
    chosen = [f"comp_lansen_1dc_{mode}_red_v1", f"comp_lansen_1dc_{mode}_nir_v1"]

    params = Parameters(collection=collection, params={
        "dt_from": "2024-08-01 00:00:00",
        "dt": "2024-08-30 00:00:00",
        "bbox": [39, 54, 40, 55],
        "products": chosen,
    })

    assert params.get("products") == chosen


@pytest.mark.parametrize("collection,mode", LAN_SEN_COLLECTIONS)
def test_lansen_composite_lists_exactly_its_products(collection, mode):
    preset_file = config.COLLECTIONS_DIR / f"{collection}.json"
    preset = json.loads(preset_file.read_text(encoding="utf-8"))

    expected = {f"comp_lansen_1dc_{mode}_{band}_v1" for band in LAN_SEN_BANDS}

    assert set(preset["_valid"]["products"]) == expected
    assert set(preset["products"]) == expected, "products must be preset by default"
    assert preset["satellites"] == ["LAN_SEN"]
    assert preset["devices"] == ["LAN_SEN"]
    assert preset["stations"] == ["SMIS"]


@pytest.mark.parametrize("collection,mode", LAN_SEN_COLLECTIONS)
def test_lansen_composite_rejects_foreign_product(fake_server, tmp_data,
                                                  collection, mode):
    with pytest.raises(ParameterError, match="not allowed"):
        Parameters(collection=collection, params={
            "dt_from": "2024-08-01 00:00:00",
            "dt": "2024-08-30 00:00:00",
            "bbox": [39, 54, 40, 55],
            "products": ["comp_lansen_1dc_other_red_v1"],
        })



# ------------------------------------------------- archive per collection

COLLECTION_ARCHIVES = [
    ("sentinel2", "unisat_hrsat", ["channel4"]),
    ("sentinel2_boa", "unisat_hrsat", ["channel8_l2a"]),
    ("landsat", "unisat_hrsat", ["ndvi"]),
    ("landsat_boa", "unisat_hrsat", ["lc2_sr_b1"]),
    ("comp_lansen_optse", "unisat_comp", None),
    ("comp_lansen_hitse", "unisat_comp", None),
]


@pytest.mark.parametrize("collection,archive,products", COLLECTION_ARCHIVES)
def test_collection_declares_its_archive(collection, archive, products):
    preset_file = config.COLLECTIONS_DIR / f"{collection}.json"
    preset = json.loads(preset_file.read_text(encoding="utf-8"))

    assert preset["archive"] == archive


@pytest.mark.parametrize("collection,archive,products", COLLECTION_ARCHIVES)
def test_archive_reaches_the_metadata_request(fake_server, tmp_data,
                                              collection, archive, products):
    query = {
        "dt_from": "2024-08-01 00:00:00",
        "dt": "2024-08-30 00:00:00",
        "bbox": [39, 54, 40, 55],
    }
    if products is not None:
        query["products"] = products

    params = Parameters(collection=collection, params=query)
    assert params.get("archive") == archive

    Metadata(params)
    assert fake_server.last_query("GetMetadata")["archive"] == [archive]
