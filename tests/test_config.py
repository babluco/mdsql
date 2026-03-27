import os
import pytest
from mdsql.config import load_config, CONFIG_PATH
import mdsql.config as config_module


class TestLoadConfig:
    def test_raw_url(self):
        """A value containing :// is used as-is without touching the config file."""
        cfg = load_config("sqlite:///test.db")
        assert cfg.database_url == "sqlite:///test.db"

    def test_named_connection(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / ".mdsql"
        cfg_file.write_text(
            'default = "dev"\n'
            "[connections.dev]\n"
            'url = "postgresql://localhost/dev"\n'
            "[connections.prod]\n"
            'url = "postgresql://localhost/prod"\n'
        )
        monkeypatch.setattr(config_module, "CONFIG_PATH", str(cfg_file))

        cfg = load_config("prod")
        assert cfg.database_url == "postgresql://localhost/prod"

    def test_default_connection(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / ".mdsql"
        cfg_file.write_text(
            'default = "local"\n'
            "[connections.local]\n"
            'url = "sqlite:///data.db"\n'
        )
        monkeypatch.setattr(config_module, "CONFIG_PATH", str(cfg_file))

        cfg = load_config(None)
        assert cfg.database_url == "sqlite:///data.db"

    def test_named_connection_not_found(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / ".mdsql"
        cfg_file.write_text(
            'default = "dev"\n'
            "[connections.dev]\n"
            'url = "sqlite:///dev.db"\n'
        )
        monkeypatch.setattr(config_module, "CONFIG_PATH", str(cfg_file))

        with pytest.raises(ValueError, match="Connection 'nope' not found"):
            load_config("nope")

    def test_missing_config_file(self, tmp_path, monkeypatch):
        monkeypatch.setattr(config_module, "CONFIG_PATH", str(tmp_path / "nonexistent"))

        with pytest.raises(ValueError, match="Config file not found"):
            load_config("somedb")

    def test_missing_default_key(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / ".mdsql"
        cfg_file.write_text(
            "[connections.dev]\n"
            'url = "sqlite:///dev.db"\n'
        )
        monkeypatch.setattr(config_module, "CONFIG_PATH", str(cfg_file))

        with pytest.raises(ValueError, match="No 'default' key"):
            load_config(None)
