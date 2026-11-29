# -*- coding: utf-8 -*-
"""
验证脚本：cctv_jkzg（CCTV《健康中国》）feed 结构与字段
==========================================
用途：对已生成的 cctv_jkzg.xml 做结构/字段自检，并与官方接口实时数据比对条数与最新一期。
用法：python test/verify_cctv_jkzg_feed.py
输出：逐项 PASS/FAIL，末尾汇总；任一 FAIL 返回非零退出码。
说明：只读仓库根 cctv_jkzg.xml 与官方接口，不写任何文件。
"""

# ===================== 参数配置区 =====================
FEED_PATH = "cctv_jkzg.xml"
FEED_NAME = "cctv_jkzg"
TOPIC_ID = "TOPC1718343404927731"
API_URL = ("https://api.cntv.cn/NewVideo/getVideoListByColumn"
           f"?id={TOPIC_ID}&n=50&sort=desc&p=1&d=&mode=0&serviceId=tvcctv")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

# ===================== 入口 =====================
import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

# ===================== 代码区 =====================
results = []


def check(label, ok, detail=""):
    results.append((label, bool(ok), detail))
    print(("PASS  " if ok else "FAIL  ") + label + (f"  [{detail}]" if detail else ""))


def main():
    root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    feed_file = os.path.join(root_path, FEED_PATH)

    tree = ET.parse(feed_file)          # 良构性
    ch = tree.getroot().find("channel")
    items = ch.findall("item")
    check("XML 良构", True)
    check("条目数为 50", len(items) == 50, f"{len(items)} 条")

    check("channel/title 含《健康中国》", "健康中国" in (ch.findtext("title") or ""),
          ch.findtext("title") or "")
    check("channel/link 指向 jkzg 栏目页",
          (ch.findtext("link") or "") == "https://tv.cctv.com/lm/jkzg/index.shtml",
          ch.findtext("link") or "")
    check("channel/ttl 为 720", ch.findtext("ttl") == "720", ch.findtext("ttl") or "空")
    check("lastBuildDate 存在", bool(ch.findtext("lastBuildDate")),
          ch.findtext("lastBuildDate") or "")

    missing = {k: 0 for k in ("title", "link", "guid", "description", "pubDate")}
    bad_abs = 0
    bad_tz = 0
    for it in items:
        for k in missing:
            if not (it.findtext(k) or "").strip():
                missing[k] += 1
        link = it.findtext("link") or ""
        if not link.startswith("https://"):
            bad_abs += 1
        desc = it.findtext("description") or ""
        if 'src="https://' not in desc:
            bad_abs += 1
        pd = it.findtext("pubDate") or ""
        if not pd.endswith("+0800"):
            bad_tz += 1
    for k, v in missing.items():
        check(f"字段非空：{k}", v == 0, f"空值 {v} 条")
    check("link 与海报均为绝对地址", bad_abs == 0, f"异常 {bad_abs} 处")
    check("pubDate 全部带 +0800", bad_tz == 0, f"缺时区 {bad_tz} 条")

    guids = [it.findtext("guid") for it in items]
    check("guid 无重复", len(set(guids)) == len(guids),
          f"{len(guids)} 条 / 去重 {len(set(guids))} 条")

    dates = [parsedate_to_datetime(it.findtext("pubDate")) for it in items]
    check("pubDate 可解析", len(dates) == len(items))

    # 与官方接口实时比对
    req = urllib.request.Request(API_URL, headers={"User-Agent": UA})
    raw = json.loads(urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore"))
    live = raw["data"]["list"]
    check("接口条数与 feed 一致", len(live) == len(items),
          f"接口 {len(live)} / feed {len(items)}")
    check("最新一期标题与接口一致", live[0]["title"] == items[0].findtext("title"),
          (items[0].findtext("title") or "")[:40])
    check("最新一期时间与接口一致",
          parsedate_to_datetime(items[0].findtext("pubDate")).strftime("%Y-%m-%d %H:%M:%S")
          == live[0]["time"],
          live[0]["time"])

    failed = [r for r in results if not r[1]]
    print(f"\n合计 {len(results)} 项，通过 {len(results) - len(failed)} 项，失败 {len(failed)} 项")
    return 1 if failed else 0


# ===================== 出口 =====================
if __name__ == "__main__":
    sys.exit(main())
