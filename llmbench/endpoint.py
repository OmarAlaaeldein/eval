"""Find and check the model server before a run, with plain fix-it messages.

Settings come from, in order: command-line flags (--base-url, --model, --api-key), environment
variables (LLMBENCH_BASE_URL, LLMBENCH_MODEL, LLMBENCH_API_KEY), then the config file. When no
base URL is set anywhere, the usual local servers are tried on their default ports. When no
model is set and the server offers exactly one, that one is used.
"""

from __future__ import annotations

import os
import re
import time
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import httpx

from .config import RunConfig

# (name, base URL) for the usual local servers on their default ports, tried in this order
KNOWN_SERVERS = [
    ("Ollama", "http://localhost:11434/v1"),
    ("LM Studio", "http://localhost:1234/v1"),
    ("llama.cpp", "http://localhost:8080/v1"),
    ("vLLM", "http://localhost:8000/v1"),
    ("SGLang", "http://localhost:30000/v1"),
]

ENV = {"base_url": "LLMBENCH_BASE_URL", "model": "LLMBENCH_MODEL", "api_key": "LLMBENCH_API_KEY"}


class EndpointError(Exception):
    """A problem with the model server, with a message that says how to fix it."""


def normalize_base_url(url: str) -> str:
    """Accept the forms people paste: no /v1, a trailing slash, or a full /chat/completions URL."""
    url = url.strip()
    if not url:
        return ""
    if "://" not in url:
        url = "http://" + url
    url = url.rstrip("/")
    for tail in ("/chat/completions", "/completions", "/models"):
        if url.endswith(tail):
            url = url[: -len(tail)]
    parts = urlsplit(url)
    if parts.path in ("", "/"):
        parts = parts._replace(path="/v1")
    return urlunsplit(parts).rstrip("/")


def apply_overrides(cfg: RunConfig, base_url: str | None = None, model: str | None = None,
                    api_key: str | None = None) -> None:
    """Fill the endpoint from flags, then environment variables, over the config file."""
    ep = cfg.raw.setdefault("endpoint", {})
    for key, flag in (("base_url", base_url), ("model", model), ("api_key", api_key)):
        value = flag if flag else os.environ.get(ENV[key])
        if value:
            ep[key] = value
    if ep.get("base_url"):
        ep["base_url"] = normalize_base_url(str(ep["base_url"]))


def server_name(base_url: str) -> str:
    for name, url in KNOWN_SERVERS:
        if urlsplit(url).port == urlsplit(base_url).port and urlsplit(base_url).hostname in ("localhost", "127.0.0.1"):
            return name
    return "the server"


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def _headers(api_key: str | None) -> dict[str, str]:
    return {"Authorization": f"Bearer {api_key or 'local'}"}


def _error_text(r: httpx.Response) -> str:
    try:
        body = r.json()
        err = body.get("error", body) if isinstance(body, dict) else body
        msg = err.get("message", err) if isinstance(err, dict) else err
        return str(msg)[:300]
    except Exception:
        return r.text[:300]


def list_models(base_url: str, api_key: str | None, timeout: float = 5.0) -> list[str]:
    try:
        r = httpx.get(base_url + "/models", headers=_headers(api_key), timeout=timeout)
    except (httpx.ConnectError, httpx.ConnectTimeout) as e:
        raise ConnectionError(str(e)) from e
    if r.status_code in (401, 403):
        raise EndpointError(
            f"{base_url} turned down the API key ({r.status_code}). Pass it with --api-key, "
            f"or set {ENV['api_key']}.")
    if r.status_code == 404:
        raise EndpointError(
            f"{base_url} answered, but has no /models there. The base URL usually ends in /v1, "
            f"for example http://localhost:11434/v1.")
    r.raise_for_status()
    data = r.json().get("data", [])
    return [m.get("id", "") for m in data if m.get("id")]


def detect_server(api_key: str | None) -> tuple[str, str, list[str]] | None:
    for name, url in KNOWN_SERVERS:
        try:
            return name, url, list_models(url, api_key, timeout=2.0)
        except (ConnectionError, EndpointError, httpx.HTTPError, ValueError):
            continue
    return None


NO_SERVER = """No model server found on this computer.
Start one, then run this again. For example:
  Ollama:     ollama pull llama3.1:8b   (Ollama runs in the background once installed)
  LM Studio:  load a model, then turn on the server in the Developer tab
  llama.cpp:  llama-server -m model.gguf --port 8080
  vLLM:       vllm serve <model> --port 8000
If your server runs elsewhere, pass --base-url, e.g. --base-url http://192.168.1.20:11434/v1"""


def _pull_hint(name: str, model: str) -> str:
    if name == "Ollama":
        return f" To download it: ollama pull {model}"
    if name == "LM Studio":
        return " Load it in LM Studio first, or use one of the names above."
    return ""


def _match(model: str, available: list[str]) -> str | None:
    if model in available:
        return model
    if f"{model}:latest" in available:  # Ollama adds :latest to untagged names
        return f"{model}:latest"
    return None


def resolve(cfg: RunConfig, chat: bool = True, out=print) -> dict[str, Any]:
    """Find the server and model, send one short chat request, and fill cfg.endpoint.

    Raises EndpointError with a fix-it message when something is wrong.
    """
    ep = cfg.raw.setdefault("endpoint", {})
    api_key = ep.get("api_key")
    base_url = normalize_base_url(str(ep.get("base_url") or ""))
    if base_url:
        name = server_name(base_url)
        try:
            available = list_models(base_url, api_key)
        except ConnectionError:
            found = detect_server(api_key)
            msg = f"Can't reach a model server at {base_url}. Is it running?"
            if found and found[1] != base_url:
                msg += f"\n{found[0]} is answering at {found[1]}. To use it: --base-url {found[1]}"
            raise EndpointError(msg) from None
        except httpx.HTTPError as e:
            raise EndpointError(f"{base_url} gave an error when asked for its models: {e}") from None
    else:
        found = detect_server(api_key)
        if not found:
            raise EndpointError(NO_SERVER)
        name, base_url, available = found
        out(f"Found {name} at {base_url}")
    ep["base_url"] = base_url

    model = str(ep.get("model") or "").strip()
    if not model:
        if len(available) == 1:
            model = available[0]
            out(f"Using its only model: {model}")
        elif not available:
            raise EndpointError(
                f"{_cap(name)} at {base_url} has no models yet." + _pull_hint(name, "llama3.1:8b")
                + " Then run this again, or pass --model.")
        else:
            listed = "\n".join(f"  {m}" for m in available[:30])
            more = f"\n  ...and {len(available) - 30} more" if len(available) > 30 else ""
            raise EndpointError(
                f"{_cap(name)} at {base_url} has {len(available)} models. Pick one with --model, e.g.\n"
                f"  llmbench run --model {available[0]}\nModels:\n{listed}{more}")
    matched = _match(model, available)
    if matched:
        model = matched
    ep["model"] = model

    if chat:
        t0 = time.time()
        try:
            r = httpx.post(base_url + "/chat/completions", headers=_headers(api_key), timeout=300.0, json={
                "model": model, "messages": [{"role": "user", "content": "Reply with the word OK."}],
                "max_tokens": 64, "temperature": 0})
        except httpx.TimeoutException:
            raise EndpointError(
                f"{_cap(name)} took more than 5 minutes to answer. The model may still be loading or be too "
                f"large for this machine. Try again, or try a smaller model.") from None
        except httpx.HTTPError as e:
            raise EndpointError(f"The chat request to {base_url} failed: {e}") from None
        if r.status_code >= 400:
            text = _error_text(r)
            if not matched and (r.status_code == 404 or re.search(r"not found|does not exist|no such model", text, re.I)):
                listed = ", ".join(available[:15]) or "none"
                raise EndpointError(
                    f"{_cap(name)} doesn't have a model called {model!r}. Models it has: {listed}."
                    + _pull_hint(name, model))
            raise EndpointError(f"{_cap(name)} turned down a test request ({r.status_code}): {text}")
        out(f"Connected: {model} on {name} at {base_url} answered in {time.time() - t0:.1f} s")
    if not cfg.run.get("name"):
        cfg.raw.setdefault("run", {})["name"] = re.sub(r"[^A-Za-z0-9._-]+", "-", model).strip("-") or "run"
    return ep
