"""Static site server plus /api/meteo-kg: the official Bishkek forecast
from Kyrgyzhydromet (www.meteo.kg), cached for 30 minutes."""
import json, re, sys, threading, time, urllib.request
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
SRC = "https://www.meteo.kg/forecast"
_cache = {"t": 0, "data": None}
_lock = threading.Lock()


def _num(s):
    return [int(x) for x in re.findall(r"-?\d+", s)]


def fetch_bishkek():
    html = urllib.request.urlopen(
        urllib.request.Request(SRC, headers={"User-Agent": "Mozilla/5.0"}), timeout=20
    ).read().decode("utf-8", "replace")
    dates = re.findall(r"<th[^>]*>\s*(\d{4}-\d{2}-\d{2})\s*</th>", html)
    i = html.find('<tbody id="490"')
    body = html[i:html.find("</tbody>", i)]
    row = body[body.find('class="location-name"'):]
    row = row[:row.find("</tr>")]
    cells = re.findall(r'<td class="data">(.*?)</td>', row, re.S)
    days = []
    for k, cell in enumerate(cells):
        item = {"date": dates[k] if k < len(dates) else None}
        for part, cls in (("night", "night-title"), ("day", "day-title")):
            m = re.search(cls + r'">.*?<img src="([^"]+)".*?</div>\s*<div>(.*?)</div>', cell, re.S)
            if m:
                t = _num(m.group(2))
                item[part] = {"icon": "https://www.meteo.kg" + m.group(1), "min": min(t), "max": max(t)}
        days.append(item)
    if not days or "day" not in days[0]:
        raise ValueError("unexpected page layout")
    return {"source": "https://www.meteo.kg/forecast", "days": days}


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
