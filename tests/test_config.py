"""config.nginx_url_for: the archive is always present in the fragment URL."""

from unisat_api import config


def test_default_archive_is_used_when_none_is_given():
    assert config.nginx_url_for(None) == config.NGINX_BASE_URL.rstrip("/")


def test_other_archive_replaces_last_path_segment():
    assert config.nginx_url_for("unisat_comp") == "http://nginx.test:8095/unisat_comp"


def test_same_archive_is_a_noop():
    assert config.nginx_url_for("unisat_hrsat") == "http://nginx.test:8095/unisat_hrsat"


def test_url_without_a_path_gets_the_archive_appended(monkeypatch):
    monkeypatch.setattr(config, "NGINX_BASE_URL", "http://nginx.test:8095")
    assert config.nginx_url_for("unisat_comp") == "http://nginx.test:8095/unisat_comp"


def test_non_archive_path_gets_the_archive_appended(monkeypatch):
    monkeypatch.setattr(config, "NGINX_BASE_URL", "http://nginx.test:8095/files")
    assert config.nginx_url_for("unisat_comp") == "http://nginx.test:8095/files/unisat_comp"


def test_without_archive_and_without_path_still_has_an_archive(monkeypatch):
    monkeypatch.setattr(config, "NGINX_BASE_URL", "http://nginx.test:8095")
    assert config.nginx_url_for(None) == "http://nginx.test:8095/unisat_hrsat"


def test_trailing_slash_is_normalised(monkeypatch):
    monkeypatch.setattr(config, "NGINX_BASE_URL", "http://nginx.test:8095/unisat_hrsat/")
    assert config.nginx_url_for("unisat_comp") == "http://nginx.test:8095/unisat_comp"
    assert config.nginx_url_for(None) == "http://nginx.test:8095/unisat_hrsat"
