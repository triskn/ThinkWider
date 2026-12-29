"""Explicit M0 diagnostic only. No credentials on disk, no user or course data."""
import argparse
import http.client
import json
import os
from urllib.parse import urlsplit


def probe(base, key, model):
    if not base or not key:
        return {"ok": False, "status": "not_configured"}
    if not model:
        return {"ok": False, "status": "select_running_model"}
    connection = None
    try:
        target = urlsplit(base)
        if (target.scheme not in ("https", "http") or not target.hostname or target.username
                or target.password or target.query or target.fragment):
            return {"ok": False, "status": "invalid_configuration"}
        client = http.client.HTTPSConnection if target.scheme == "https" else http.client.HTTPConnection
        connection = client(target.hostname, target.port, timeout=25)
        root = target.path.rstrip("/")
        if not root.endswith("/v1"):
            root += "/v1"
        data = {"model": model, "stream": False, "max_tokens": 64, "temperature": 0,
                "messages": [{"role": "user", "content": "Reply with the number 42 and nothing else."}],
                "chat_template_kwargs": {"enable_thinking": False}}
        connection.request("POST", root + "/chat/completions", json.dumps(data).encode(),
                           {"Content-Type": "application/json", "Authorization": "Bearer " + key})
        response = connection.getresponse()
        if response.status != 200:
            return {"ok": False, "status": f"http_{response.status}"}
        result = json.loads(response.read(65536))
        content = result["choices"][0]["message"]["content"]
        good = isinstance(content, str) and content.strip() == "42"
        return {"ok": good, "status": "text_confirmed" if good else "unexpected_text"}
    except (OSError, ValueError, KeyError, IndexError, TypeError, http.client.HTTPException):
        return {"ok": False, "status": "unavailable_or_invalid"}
    finally:
        if connection:
            connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Probe the platform endpoint with a fixed test prompt")
    parser.add_argument("--model", default="", help="Already running text model identifier")
    args = parser.parse_args()
    result = probe(os.getenv("TIINY_BASE_URL"), os.getenv("TIINY_API_KEY"), args.model)
    print(json.dumps(result))
    raise SystemExit(0 if result["ok"] else 1)
