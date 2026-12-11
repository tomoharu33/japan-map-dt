"""N02 の駅（ホームの線分・路線ごとに別地物）を、駅名ラベル用の点データにまとめる。

同じ駅名で約600m以内にあるものを1駅とし、まとめた数を n（乗り入れ路線数の目安）とする。
出力: Point の GeoJSON。properties = {name, n}。n の大きい順。
"""
import json
import sys

src, dst = sys.argv[1], sys.argv[2]
features = json.load(open(src, encoding="utf-8"))["features"]


def mid_point(g):
    if g["type"] == "LineString":
        line = g["coordinates"]
    elif g["type"] == "MultiLineString":
        line = max(g["coordinates"], key=len)
    else:
        return None
    return line[len(line) // 2] if line else None


by_name = {}
for f in features:
    name = (f["properties"].get("N02_005") or "").strip()
    pt = mid_point(f["geometry"]) if f.get("geometry") else None
    if not name or not pt:
        continue
    group = by_name.setdefault(name, [])
    for s in group:
        if abs(s["lat"] - pt[1]) < 0.006 and abs(s["lng"] - pt[0]) < 0.007:
            s["n"] += 1
            s["lat"] += (pt[1] - s["lat"]) / s["n"]
            s["lng"] += (pt[0] - s["lng"]) / s["n"]
            break
    else:
        group.append({"name": name, "lat": pt[1], "lng": pt[0], "n": 1})

stations = sorted((s for g in by_name.values() for s in g), key=lambda s: -s["n"])
out = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {"name": s["name"], "n": s["n"]},
            "geometry": {"type": "Point", "coordinates": [round(s["lng"], 5), round(s["lat"], 5)]},
        }
        for s in stations
    ],
}
with open(dst, "w", encoding="utf-8") as fp:
    json.dump(out, fp, ensure_ascii=False, separators=(",", ":"))
print(len(features), "->", len(stations), "stations")
print("top:", [(s["name"], s["n"]) for s in stations[:12]])
