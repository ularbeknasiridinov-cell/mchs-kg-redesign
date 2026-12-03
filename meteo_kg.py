"""Official Bishkek forecast from Kyrgyzhydromet (www.meteo.kg).
Run directly to write data/meteo-kg.json (used by GitHub Pages)."""
import json, os, re, sys, urllib.request

SRC = "https://www.meteo.kg/forecast"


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


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "data/meteo-kg.json"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(fetch_bishkek(), f, ensure_ascii=False, indent=1)
    print("saved", out)
