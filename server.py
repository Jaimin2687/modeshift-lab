import argparse
import csv
import json
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from measured import MAX_BYTES, evaluate
from observed import analyse
from model import DATA, geojson, parameters, run

WEB = Path(__file__).parent / "web"


@lru_cache(maxsize=64)
def cached(payload):
    return run(json.loads(payload))


@lru_cache(maxsize=1)
def observed_snapshot():
    return analyse()


class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, mime):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        route = urlsplit(self.path).path
        if route == "/api/observed":
            return self.send(200, json.dumps(observed_snapshot()).encode(), "application/json")
        if route == "/api/plazas":
            report = WEB.parent / "data/ihmcl_bhubaneswar_2026_10.csv"
            with report.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            return self.send(200, json.dumps(rows).encode(), "application/json")
        if route == "/api/network":
            return self.send(200, json.dumps(DATA).encode(), "application/json")
        assets = {"/": ("observed.html","text/html"), "/demo": ("index.html","text/html"), "/observed.js": ("observed.js","text/javascript"), "/measured-format": ("measured-format.txt","text/plain"), "/app.js":("app.js","text/javascript"), "/style.css":("style.css","text/css")}
        if route not in assets:
            return self.send_error(404)
        name, mime = assets[route]
        self.send(200, (WEB / name).read_bytes(), mime + "; charset=utf-8")

    def do_POST(self):
        if self.path == "/api/observed/scenarios":
            return self.send(422, json.dumps(observed_snapshot()["forecast"]).encode(), "application/json")
        if self.path not in ("/api/measured/run","/api/scenarios","/api/geojson"):
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length","0"))
            if not 0 < size <= (MAX_BYTES if self.path == "/api/measured/run" else 8192):
                return self.send_error(413)
            document = json.loads(self.rfile.read(size))
            if self.path == "/api/measured/run":
                result = evaluate(document)
                return self.send(200, json.dumps(result, allow_nan=False).encode(), "application/json")
            payload = parameters(document)
            result = cached(json.dumps(payload, sort_keys=True))
            if self.path == "/api/geojson":
                result = geojson(result)
            self.send(200, json.dumps(result, allow_nan=False).encode(), "application/json")
        except (ValueError, TypeError, OverflowError, RecursionError) as exc:
            self.send(400, json.dumps({"error":str(exc)}).encode(),"application/json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8722)
    args = parser.parse_args()
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
