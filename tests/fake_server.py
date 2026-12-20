"""A minimal OpenAI-compatible server for tests. Answers the smoke questions correctly."""

from __future__ import annotations

import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ANSWERS = {"17 + 25": "42", "9 times 8": "72", "100 minus 37": "63", "144 divided by 12": "12", "15 squared": "225"}


CODE = {
    "def aabb_overlap": "```python\ndef aabb_overlap(a, b):\n    ax, ay, aw, ah = a\n    bx, by, bw, bh = b\n"
                        "    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah\n```",
}


def answer(messages: list[dict]) -> str:
    text = " ".join(str(m.get("content", "")) for m in messages)
    for k, v in CODE.items():
        if k in text:
            return v
    for k, v in ANSWERS.items():
        if k in text:
            return v
    m = re.search(r"ANSWER", text)
    return "ANSWER: A" if m else "The answer is 42."


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # quiet
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            return self._json({"object": "list", "data": [{"id": "fake", "object": "model"}]})
        self._json({"error": "not found"}, 404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        req = json.loads(self.rfile.read(length) or b"{}")
        if not self.path.rstrip("/").endswith("/chat/completions"):
            return self._json({"error": "not found"}, 404)
        model = req.get("model", "fake")
        if model == "missing-model":  # behaves like Ollama for a model that isn't pulled
            return self._json({"error": {"message": f'model "{model}" not found, try pulling it first'}}, 404)
        text = answer(req.get("messages", []))
        if req.get("stream"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            tokens = (text + " ") * 5
            pieces = tokens.split(" ")
            for p in pieces:
                chunk = {"id": "x", "object": "chat.completion.chunk", "created": 0, "model": model,
                         "choices": [{"index": 0, "delta": {"content": p + " "}, "finish_reason": None}]}
                self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
                self.wfile.flush()
                time.sleep(0.002)
            usage = {"id": "x", "object": "chat.completion.chunk", "created": 0, "model": model, "choices": [],
                     "usage": {"prompt_tokens": 10, "completion_tokens": len(pieces), "total_tokens": 10 + len(pieces)}}
            self.wfile.write(f"data: {json.dumps(usage)}\n\ndata: [DONE]\n\n".encode())
            return
        self._json({
            "id": "x", "object": "chat.completion", "created": int(time.time()), "model": model,
            "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 3, "total_tokens": 13},
        })


def start() -> tuple[ThreadingHTTPServer, str]:
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/v1"
