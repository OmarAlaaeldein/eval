"""Finding the server and model, and the fix-it messages when something is wrong."""

import socket

import pytest

from llmbench import endpoint
from llmbench.cli import main
from llmbench.config import RunConfig
from llmbench.endpoint import EndpointError, apply_overrides, normalize_base_url, resolve

@pytest.fixture(autouse=True)
def no_env(monkeypatch):
    for v in endpoint.ENV.values():
        monkeypatch.delenv(v, raising=False)


def _closed_port_url() -> str:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return f"http://127.0.0.1:{port}/v1"


@pytest.mark.parametrize("given,want", [
    ("http://localhost:11434", "http://localhost:11434/v1"),
    ("localhost:11434/", "http://localhost:11434/v1"),
    ("http://localhost:8000/v1/", "http://localhost:8000/v1"),
    ("http://localhost:8000/v1/chat/completions", "http://localhost:8000/v1"),
    ("https://example.org/api/v1", "https://example.org/api/v1"),
])
def test_normalize_base_url(given, want):
    assert normalize_base_url(given) == want


def test_flags_beat_env_beat_config(monkeypatch):
    cfg = RunConfig({"endpoint": {"base_url": "http://a:1/v1", "model": "from-file"}})
    monkeypatch.setenv("LLMBENCH_MODEL", "from-env")
    monkeypatch.setenv("LLMBENCH_BASE_URL", "http://b:2")
    apply_overrides(cfg, model="from-flag")
    assert cfg.endpoint["model"] == "from-flag"
    assert cfg.endpoint["base_url"] == "http://b:2/v1"


def test_only_model_is_used_when_none_given(url):
    cfg = RunConfig({"endpoint": {"base_url": url}})
    ep = resolve(cfg, out=lambda *_: None)
    assert ep["model"] == "fake"
    assert cfg.run["name"] == "fake"


def test_wrong_model_name_lists_the_models(url):
    cfg = RunConfig({"endpoint": {"base_url": url, "model": "missing-model"}})
    with pytest.raises(EndpointError, match="doesn't have a model called 'missing-model'.*fake"):
        resolve(cfg, out=lambda *_: None)


def test_server_not_running():
    cfg = RunConfig({"endpoint": {"base_url": _closed_port_url(), "model": "x"}})
    with pytest.raises(EndpointError, match="Can't reach a model server"):
        resolve(cfg, out=lambda *_: None)


def test_no_server_anywhere(monkeypatch):
    monkeypatch.setattr(endpoint, "KNOWN_SERVERS", [("Ollama", _closed_port_url())])
    with pytest.raises(EndpointError, match="No model server found"):
        resolve(RunConfig({}), out=lambda *_: None)


def test_server_is_found_on_a_known_port(url, monkeypatch):
    monkeypatch.setattr(endpoint, "KNOWN_SERVERS", [("Ollama", _closed_port_url()), ("LM Studio", url)])
    ep = resolve(RunConfig({}), out=lambda *_: None)
    assert ep["base_url"] == url and ep["model"] == "fake"


def test_check_command_with_env_vars(url, monkeypatch, capsys):
    monkeypatch.setenv("LLMBENCH_BASE_URL", url)
    assert main(["check"]) == 0
    assert "Connected: fake" in capsys.readouterr().out


def test_run_stops_before_any_task_when_the_server_is_down(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["run", "--base-url", _closed_port_url(), "--model", "x"]) == 2
    assert "Can't reach" in capsys.readouterr().err
    assert not (tmp_path / "results").exists()


def test_readme_first_run_from_any_folder(url, tmp_path, monkeypatch):
    """The README's first run: no config file, no YAML edits, run from outside the repo."""
    import json

    monkeypatch.chdir(tmp_path)
    assert main(["run", "--tier", "offline", "--base-url", url]) == 0
    run_dir = next((tmp_path / "results").iterdir())
    assert run_dir.name.startswith("fake-")
    scores = json.loads((run_dir / "scores.json").read_text())
    assert {t["id"] for t in scores["tasks"]} == {"structured_output", "gamedev_logic", "cfdquery"}
    assert not scores["errors"]
