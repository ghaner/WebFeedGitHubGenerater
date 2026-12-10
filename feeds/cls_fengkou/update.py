# -*- coding: utf-8 -*-
"""
代码块名称: 财联社「今日风口」单源更新脚本
主要功能: 每次运行现取 Next.js buildId → 拼 _next/data 接口 → 验证能解析出题材；
          接口不可用则自动降级首页 HTML；同一解析函数通吃 JSON 与 __NEXT_DATA__；
          提取 0 条不覆盖已发布 XML；内容无实质变化时不重写文件（避免无意义提交）。

代码块入口: python feeds/cls_fengkou/update.py
参数配置区: config/feed_config.py
代码块出口: 生成/保留 <仓库根>/cls_fengkou.xml；退出码 0=成功（含「无变化」），1=失败
"""

# ============ 参数配置区 ============

import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "config"))

import feed_config as CFG  # noqa: E402
import generate_feed as gf  # noqa: E402

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
TIMEOUT = 25
TZ8 = timezone(timedelta(hours=8))
OUT_PATH = os.path.join(ROOT, CFG.FEED_NAME + ".xml")

BUILD_ID_RGX = re.compile(r'"buildId":"([^"]+)"')
NEXT_DATA_RGX = re.compile(
    r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', re.S)

# ============ 入口 ============


def main():
    print("=== 源：%s | 频率：%s ===" % (CFG.FEED_NAME, CFG.CRON_LABEL))
    old = read_text(OUT_PATH)

    build_id, probe_url = fetch_build_id()
    source, url = pick_source(build_id)
    if source is None:
        return report_failure("接口与首页都取不到题材，保留上一份 feed")

    print("  buildId  : %s（探针 %s）" % (build_id or "未取到", probe_url))
    print("  输入源   : %s → %s" % (source, url))

    gf.PARSERS[CFG.FEED_NAME] = parse_tuyeres
    cfg = {
        "name": CFG.FEED_NAME,
        "parser": CFG.FEED_NAME,
        "url": url,
        "feed_title": CFG.FEED_TITLE,
        "feed_link": CFG.FEED_LINK,
        "feed_desc": CFG.FEED_DESC,
        "ttl": CFG.TTL_MINUTES,
        "template": CFG.ITEM_CONTENT_TMPL,
    }
    gf.run_one(cfg, ua=UA, timeout=TIMEOUT)

    new = read_text(OUT_PATH)
    if old and new and same_content(old, new):
        write_text(OUT_PATH, old)
        print("  ⏸  内容无实质变化：不重写文件（lastBuildDate 保持不动）")
        return 0
    if not new or new == old:
        return report_failure("本次未生成新内容，保留上一份 feed")
    print("  ✅ 已更新：%s" % OUT_PATH)
    return 0

# ============ 代码区 ============


def http_get(url):
    """返回 (http 状态码, 文本)；网络异常按状态 0 处理，不抛"""
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/json,*/*",
        "Accept-Language": "zh-CN,zh;q=0.9",
    })
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, (e.read() or b"").decode("utf-8", "replace")
    except Exception:
        return 0, ""


def fetch_build_id():
    """先抓 10 KB 探针页取 buildId，失败再抓首页；返回 (buildId 或 None, 实际用到的页)"""
    for url in (CFG.BUILD_ID_PROBE, CFG.PAGE_URL):
        status, text = http_get(url)
        m = BUILD_ID_RGX.search(text) if status == 200 else None
        if m:
            return m.group(1), url
    return None, CFG.PAGE_URL


def dig(obj, path):
    cur = obj
    for seg in path:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(seg)
    return cur


def read_rows(text):
    """从接口 JSON 或首页 __NEXT_DATA__ 里取题材数组；取不到返回 []"""
    try:
        if '<script id="__NEXT_DATA__"' in text:
            m = NEXT_DATA_RGX.search(text)
            obj = json.loads(m.group(1))["props"] if m else None
        else:
            obj = json.loads(text)
        rows = dig(obj, CFG.TRUTH_PATH)
        return rows if isinstance(rows, list) else []
    except Exception:
        return []


def pick_source(build_id):
    """接口可用就用接口，否则降级首页；返回 (源标识, url)，两者都不可用返回 (None, '')"""
    if build_id:
        api_url = CFG.API_URL_TPL % build_id
        status, text = http_get(api_url)
        if status == 200 and read_rows(text):
            return "接口", api_url
    status, text = http_get(CFG.PAGE_URL)
    if status == 200 and read_rows(text):
        return "首页(降级)", CFG.PAGE_URL
    return None, ""


def pick_lead_stock(row):
    """取领涨股（接口 stocks[0]）：返回 (名称, StockID)；无领涨股时返回 ("—", "")"""
    stocks = row.get("stocks")
    if not isinstance(stocks, list) or not stocks:
        return "—", ""
    head = stocks[0] if isinstance(stocks[0], dict) else {}
    name = str(head.get("name") or "").strip()
    code = str(head.get("StockID") or "").strip()
    return (name, code) if name else ("—", "")


def doubao_href(text):
    """把分析指令拼成豆包 url-action 链接：结构字符照用户模板，只对 text 值做 percent 编码

    必须编码：驱动文本常含 %（如「同比增长23.2%」）与 & ，不编码会截断 query、
    把 %2 之类当成转义序列。结构部分的 %22 引号编码保持原样、不再二次编码。
    """
    return CFG.DOUBAO_URL_PREFIX + urllib.parse.quote(text, safe="") + CFG.DOUBAO_URL_SUFFIX


def parse_tuyeres(text, cfg):
    """专解 ...recommendSubjectData.today_tuyeres；同一份逻辑兼容接口 JSON 与首页 HTML"""
    rows = read_rows(text)
    if not rows:
        return []
    now_bj = datetime.now(TZ8)
    pub = gf.to_rfc822(now_bj.replace(hour=9, minute=0, second=0, microsecond=0),
                       "+0800")
    items = []
    for row in rows:
        sid = str(row.get("subject_id") or "")
        subject = str(row.get("subject_name") or "").strip()
        if not sid or not subject:
            continue
        driver = str(row.get("driver") or "").strip() or "（本期未提供驱动说明）"
        stock_name, stock_code = pick_lead_stock(row)
        item = {
            "title": CFG.ITEM_TITLE_TMPL.format(name=subject),
            "link": CFG.ITEM_LINK_TMPL.format(sid=sid),
            "driver": driver,
            "stock_name": stock_name,
            "href_stock": CFG.STOCK_URL_TPL % stock_code,
            "pubDate": pub,
        }
        for key, prompt in CFG.DOUBAO_PROMPTS:
            item["href_" + key] = doubao_href(prompt.format(driver=driver,
                                                            name=stock_name))
        items.append(item)
    return items


def strip_volatile(xml):
    """去掉会自然变化的行，只留内容指纹（用于判断「有没有实质变化」）"""
    return "\n".join(ln.strip() for ln in xml.splitlines()
                     if not ln.strip().startswith(("<lastBuildDate", "<pubDate")))


def same_content(a, b):
    return strip_volatile(a) == strip_volatile(b)


def read_text(path):
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def report_failure(msg):
    print("  ⚠️  %s" % msg)
    return 1

# ============ 出口 ============


if __name__ == "__main__":
    sys.exit(main())
