"""诊断 seedog 抓取：验证是否能拿到真实页面并解析出条目。只读，不改写 feed。"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import generate_feed as g

with open(os.path.join(ROOT, "src", "sources.json"), encoding="utf-8") as f:
    conf = json.load(f)
cfg = next(s for s in conf["sources"] if s["name"] == "seedog")
ua = conf.get("ua", "Mozilla/5.0")
timeout = conf.get("timeout", 40)

html = g.fetch_document(cfg, ua, timeout, g.parse_seedog)
print("HTML 长度:", len(html))
print("挑战标记:", [m for m in g.CHALLENGE_MARKERS if m in html.lower()])
print("class=cover 次数:", html.count('class="cover"'))
print("COVER_RE 匹配块数:", len(g.COVER_RE.findall(html)))
items = g.parse_seedog(html, cfg)
print("解析条目数:", len(items))
for it in items[:3]:
    print("  ", it.get("title"), "|", it.get("link"))
with open(os.path.join(ROOT, "test", "seedog_current.html"), "w", encoding="utf-8") as f:
    f.write(html)
print("页面已保存到 test/seedog_current.html")
