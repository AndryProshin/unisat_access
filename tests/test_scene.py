"""Scene: product classification, links, resolution and downloads."""

from pathlib import Path

import pytest

from unisat_api import config


# download() warns about the virtual product in the fixture scene; that
# behaviour has its own dedicated test below.
pytestmark = pytest.mark.filterwarnings("ignore:Virtual products skipped")


def test_classify_products_splits_virtual(scene_obj):
    physical, virtual = scene_obj._classify_products()

    assert set(physical) == {"channel8_l2a", "channel4_l2a", "s2_scl"}
    assert virtual == ["v_color"]


def test_get_fragments_warns_about_virtual_products(scene_obj):
    with pytest.warns(UserWarning, match="v_color"):
        fragments = scene_obj.get_fragments()

    assert len(fragments) == 4
    assert set(fragments[0]) == {"channel8_l2a", "channel4_l2a", "s2_scl"}
    assert fragments[0]["channel8_l2a"] == "product/04640/92217.tif"


def test_to_http_and_to_vsicurl(scene_obj):
    with pytest.warns(UserWarning):
        fragment = scene_obj.get_fragments()[0]

    http = scene_obj.to_http(fragment)
    vsicurl = scene_obj.to_vsicurl(fragment)

    assert http["channel8_l2a"] == f"{config.NGINX_BASE_URL}/product/04640/92217.tif"
    assert vsicurl["channel8_l2a"] == (
        f"/vsicurl/{config.NGINX_BASE_URL}/product/04640/92217.tif"
    )


def test_get_resolution_edge_cases(scene_obj):
    assert scene_obj.get_resolution("channel8_l2a") == 10.0
    assert scene_obj.get_resolution("v_color") is None
    assert scene_obj.get_resolution("unknown_product") is None


# ------------------------------------------------------------ downloads

def test_download_flat(scene_obj, tmp_data, capsys):
    result = scene_obj.download(download_subdir="flat_demo", flat=True)

    assert len(result["files"]) == 12  # 4 fragments x 3 physical products

    root = Path(result["download_dir"])
    names = {path.name for path in root.iterdir()}
    assert "20240828_084506_frag0_channel8_l2a.tif" in names
    assert "_params.json" in names
    assert "_metadata.txt" in names

    log = Path(result["metadata_file"]).read_text(encoding="utf-8").splitlines()
    assert log[0].startswith("dt|satellite|device|station|fragment|product")
    assert len(log) == 13  # header + 12 rows
    capsys.readouterr()


def test_download_keeps_original_structure(scene_obj, tmp_data, capsys):
    result = scene_obj.download(download_subdir="tree_demo")

    root = Path(result["download_dir"])
    assert (root / "product" / "04640" / "92217.tif").is_file()
    capsys.readouterr()


def test_download_writes_params_file_once(scene_obj, tmp_data, capsys):
    scene_obj.download(download_subdir="params_demo", flat=True)
    params_file = Path(config.DOWNLOAD_DIR) / "params_demo" / "_params.json"
    first = params_file.read_bytes()

    scene_obj.download(download_subdir="params_demo", flat=True)
    assert params_file.read_bytes() == first
    capsys.readouterr()


def test_download_twice_keeps_log_unique(scene_obj, tmp_data, capsys):
    scene_obj.download(download_subdir="twice_demo", flat=True)
    result = scene_obj.download(download_subdir="twice_demo", flat=True)

    log = Path(result["metadata_file"]).read_text(encoding="utf-8").splitlines()
    assert len(log) == 13  # header + 12 rows, no repeats
    capsys.readouterr()


# ------------------------------------------------------- PNG products

def test_get_product_with_max_size_sends_size(scene_obj, fake_server, tmp_data, capsys):
    scene_obj.get_product(product="v_color", products_subdir="products", max_size=512)

    url = fake_server.urls()[-1]
    assert "WIDTH=512" in url
    assert "HEIGHT=512" in url  # the test bbox is square
    capsys.readouterr()


def test_get_products_skips_unknown_product(scene_obj, tmp_data, capsys):
    with pytest.warns(UserWarning, match="not found"):
        paths = scene_obj.get_products(
            products=["channel8_l2a", "bogus_product"],
            products_subdir="products",
            max_size=64,
        )

    assert len(paths) == 1
    capsys.readouterr()


def test_get_product_without_max_size_uses_default_size(
    scene_obj, fake_server, tmp_data, capsys
):
    from unisat_api.scene import DEFAULT_PRODUCT_SIZE

    scene_obj.get_product(product="v_color", products_subdir="products")

    url = fake_server.urls()[-1]
    assert f"WIDTH={DEFAULT_PRODUCT_SIZE}" in url
    assert f"HEIGHT={DEFAULT_PRODUCT_SIZE}" in url
    capsys.readouterr()



# ------------------------------------------------------------- archives

def test_http_base_follows_the_scene_archive(api_payloads):
    from unisat_api.scene import Scene

    scene = Scene(
        api_payloads["GetMetadata"]["DATA"][0],
        {"bbox": [39, 54, 40, 55], "archive": "unisat_comp"},
        config.METADATA_BASE_URL,
        30,
    )

    fragment = {"comp_lansen_1dc_optse_red_v1": "product/04640/92217.tif"}
    http = scene.to_http(fragment)
    vsicurl = scene.to_vsicurl(fragment)

    assert http["comp_lansen_1dc_optse_red_v1"] == (
        "http://nginx.test:8095/unisat_comp/product/04640/92217.tif"
    )
    assert vsicurl["comp_lansen_1dc_optse_red_v1"] == (
        "/vsicurl/http://nginx.test:8095/unisat_comp/product/04640/92217.tif"
    )


def test_default_archive_keeps_nginx_url(scene_obj):
    assert scene_obj.http_base == config.NGINX_BASE_URL.rstrip("/")


def test_fragments_request_carries_the_archive(fake_server, api_payloads):
    from unisat_api.scene import Scene

    scene = Scene(
        api_payloads["GetMetadata"]["DATA"][0],
        {"bbox": [39, 54, 40, 55], "archive": "unisat_comp"},
        config.METADATA_BASE_URL,
        30,
    )

    with pytest.warns(UserWarning):
        scene.get_fragments()

    assert fake_server.last_query("GetSeanceProducts")["archive"] == ["unisat_comp"]
