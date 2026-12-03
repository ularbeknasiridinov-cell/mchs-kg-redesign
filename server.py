"""Static site server plus /api/meteo-kg: the official Bishkek forecast
from Kyrgyzhydromet (www.meteo.kg), cached for 30 minutes."""
import json, sys, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
from meteo_kg import fetch_bishkek

_cache = {"t": 0, "data": None}
_lock = threading.Lock()


class H(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] != "/api/meteo-kg":
            return super().do_GET()
        with _lock:
            if not _cache["data"] or time.time() - _cache["t"] > 1800:
                try:
                    _cache["data"] = fetch_bishkek()
                    _cache["t"] = time.time()
                except Exception as e:  # keep the last good copy if there is one
                    if not _cache["data"]:
                        self.send_response(502); self.end_headers()
                        self.wfile.write(str(e).encode()); return
            body = json.dumps(_cache["data"], ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


ThreadingHTTPServer(("", PORT), H).serve_forever()
