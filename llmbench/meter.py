"""Measure local cost: time to first token, decode speed, and GPU memory and power.

Sends a fixed set of prompts to the endpoint with streaming on, one at a time,
so numbers are comparable across models. GPU numbers come from `nvidia-smi`
when it is installed; otherwise they are left out.
"""

from __future__ import annotations

import json
import shutil
import statistics
import subprocess
import threading
import time
from typing import Any

import httpx

from .config import RunConfig

PROMPTS = [
    ("short", "Explain in three sentences why the sky is blue."),
    ("medium", "Write a Python function that parses an ISO 8601 date string without using datetime, "
               "with docstring and three test cases."),
    ("long_in", "Summarise the following text in five bullet points.\n\n" + ("Local models trade quality for "
                "privacy, cost and latency. Quantization shrinks memory use but can hurt accuracy. " * 120)),
]


class GpuSampler:
    """Samples GPU memory (MiB) and power (W) every 0.25 s while running."""

    def __init__(self) -> None:
        self.enabled = shutil.which("nvidia-smi") is not None
        self.mem: list[float] = []
        self.power: list[float] = []
        self._stop = threading.Event()
        self._t: threading.Thread | None = None

    def _poll(self) -> None:
        while not self._stop.is_set():
            try:
                out = subprocess.run(
                    ["nvidia-smi", "--query-gpu=memory.used,power.draw", "--format=csv,noheader,nounits"],
                    capture_output=True, text=True, timeout=5,
                ).stdout
                mem = power = 0.0
                for line in out.strip().splitlines():
                    m, p = (x.strip() for x in line.split(","))
                    mem += float(m)
                    power += float(p) if p not in ("[N/A]", "") else 0.0
                self.mem.append(mem)
                self.power.append(power)
            except Exception:
                pass
            self._stop.wait(0.25)

    def __enter__(self) -> "GpuSampler":
        if self.enabled:
            self._t = threading.Thread(target=self._poll, daemon=True)
            self._t.start()
        return self

    def __exit__(self, *exc: Any) -> None:
        self._stop.set()
        if self._t:
            self._t.join(timeout=2)


def stream_once(client: httpx.Client, url: str, model: str, prompt: str, max_tokens: int, api_key: str) -> dict[str, Any]:
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    start = time.perf_counter()
    first = None
    chunks = 0
    usage = None
    with client.stream("POST", url, json=body, headers={"Authorization": f"Bearer {api_key}"}) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                obj = json.loads(data)
            except json.JSONDecodeError:
                continue
            if obj.get("usage"):
                usage = obj["usage"]
            for ch in obj.get("choices", []):
                delta = ch.get("delta", {}) or {}
                if delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning"):
                    if first is None:
                        first = time.perf_counter()
                    chunks += 1
    end = time.perf_counter()
    out_tokens = (usage or {}).get("completion_tokens") or chunks
    decode_time = (end - first) if first else None
    return {
        "ttft_s": (first - start) if first else None,
        "total_s": end - start,
        "output_tokens": out_tokens,
        "prompt_tokens": (usage or {}).get("prompt_tokens"),
        "decode_tok_per_s": (out_tokens - 1) / decode_time if decode_time and out_tokens > 1 else None,
        "token_count_source": "usage" if usage else "chunks",
    }


def run_meter(cfg: RunConfig, repeats: int = 3, max_tokens: int = 256) -> dict[str, Any]:
    ep = cfg.endpoint
    url = ep["base_url"].rstrip("/") + "/chat/completions"
    api_key = str(ep.get("api_key") or "local")
    per_prompt: dict[str, list[dict[str, Any]]] = {}
    with httpx.Client(timeout=600) as client:
        stream_once(client, url, ep["model"], "Say hi.", 8, api_key)  # warm-up / model load
        with GpuSampler() as gpu:
            t0 = time.perf_counter()
            for name, prompt in PROMPTS:
                per_prompt[name] = [stream_once(client, url, ep["model"], prompt, max_tokens, api_key)
                                    for _ in range(repeats)]
            elapsed = time.perf_counter() - t0

    def med(xs: list[float | None]) -> float | None:
        xs2 = [x for x in xs if x is not None]
        return statistics.median(xs2) if xs2 else None

    summary = {
        name: {
            "ttft_s": med([r["ttft_s"] for r in runs]),
            "decode_tok_per_s": med([r["decode_tok_per_s"] for r in runs]),
            "prompt_tokens": med([r["prompt_tokens"] for r in runs]),
        }
        for name, runs in per_prompt.items()
    }
    total_out = sum(r["output_tokens"] for runs in per_prompt.values() for r in runs)
    result: dict[str, Any] = {"per_prompt": summary, "runs": per_prompt, "elapsed_s": elapsed}
    if gpu.enabled and gpu.mem:
        avg_power = statistics.mean(gpu.power) if gpu.power else None
        result["gpu"] = {
            "peak_mem_mib": max(gpu.mem),
            "avg_power_w": avg_power,
            "energy_j_per_output_token": (avg_power * elapsed / total_out) if avg_power and total_out else None,
        }
    else:
        result["gpu"] = None
    return result
