"""Metadata: sequence behaviour, products info wiring, error handling."""

import pytest

from unisat_api.exceptions import MetadataError
from unisat_api.metadata import Metadata


def test_len_iter_and_index(metadata_obj):
    assert len(metadata_obj) == 2

    scenes = list(metadata_obj)
    assert len(scenes) == 2
    assert scenes[0].dt == "2024-08-28 08:45:06"
    assert scenes[1].satellite == "SENTINEL-2B"

    first = metadata_obj[0]
    assert first.station == "ESA"
    assert first.device == "MSI_BOA"


def test_scene_gets_its_products_info_slice(metadata_obj):
    scene = metadata_obj[0]

    assert scene.get_resolution("channel8_l2a") == 10.0
    assert scene.get_resolution("channel11_l2a") == 20.0
    assert scene.get_resolution("v_color") is None


def test_query_lists_are_comma_separated(fake_server, metadata_obj):
    query = fake_server.last_query("GetMetadata")

    assert query["products"] == ["channel8_l2a,channel4_l2a,s2_scl"]
    assert query["bbox"] == ["39,54,40,55"]
    assert query["limit"] == ["2"]


def test_raw_json_is_exposed(metadata_obj):
    assert "DATA" in metadata_obj.raw_json


def test_error_payload_raises_metadata_error(fake_server, params_obj):
    fake_server.responses["GetMetadata"] = {"error": "bad request"}

    with pytest.raises(MetadataError, match="DATA"):
        Metadata(params_obj)
