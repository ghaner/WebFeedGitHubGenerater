# -*- coding: utf-8 -*-
"""
通用「网址 → RSS」生成器（本地版，绕开反爬）
==========================================
把任意「按更新排序的列表页」做成标准 RSS 2.0，每个网址一个 <域名>.xml。
全部逻辑由仓库根目录的 sources.json 驱动：新增一个网址 = 在 sources 里加一条配置，
无需改代码（简单站点用 parser:"generic" + 正则；复杂站点可加一个专用 parser 函数）。

依赖：仅 Python 标准库（urllib + re + xml），无需 pip install。
用法：python feeds/<name>/update.py（一源一脚本，正式入口）
      python src/generate_feed.py [源名]（兼容旧全量模式；不带源名则处理全部源）
输出：仓库根目录 <name>.xml（由 GitHub Pages 以 https://<用户>.github.io/<仓库>/<name>.xml 提供公网订阅 URL）

字段说明（seedog 示例，与 rsseverything 项目可重复搜索模式一一对应）：
  poster 海报图URL(绝对) | link 详情绝对链接 | title 片名
  meta 年份/类型/地区/语言/主演 | cats 分类 | douban 豆瓣链接(绝对) | douban_rate 豆瓣评分
"""

import os
import re
import sys
import json
import datetime
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from xml.sax.saxutils import escape

# ===================== 路径解析（无论从哪个工作目录调用都正确） =====================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
CONFIG_PATH = os.path.join(SCRIPT_DIR, "sources.json")
SECRETS_PATH = os.path.join(SCRIPT_DIR, "local_secrets.json")

# ===================== 环境变量注入（cookie 等敏感值不入库） =====================
def load_local_secrets():
    """把 src/local_secrets.json 的键值注入环境变量（已存在的不覆盖）。
    该文件在 .gitignore 中，仅本机使用；云端由 GitHub Actions Secrets 提供同名变量。"""
    if not os.path.exists(SECRETS_PATH):
        return
    try:
        with open(SECRETS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print("⚠️  local_secrets.json 读取失败：%s" % e)
        return
    for k, v in data.items():
        os.environ.setdefault(k, str(v))


def expand_env(text):
    """把 "${VAR}" 替换为环境变量值（未设置则为空串）。不含占位符原样返回。"""
    if not text or "${" not in text:
        return text
    return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}",
                  lambda m: os.environ.get(m.group(1), ""), text)

# ===================== 反爬挑战页特征（命中则跳过该源，保留旧 feed） =====================
CHALLENGE_MARKERS = [
    "cdndefend", "verifying your browser", "just a moment",
    "cf-mitigated", "challenges.cloudflare.com",
]

# ===================== seedog.cc 专用解析（已用真实页面验证） =====================
COVER_RE = re.compile(r'<div class="cover">(.*?</ul>\s*</div>)', re.S)
UL_RE = re.compile(r'<ul>(.*?)</ul>', re.S)
LI_RE = re.compile(r'<li>(.*?)</li>', re.S)
IMG_RE = re.compile(r'<img[^>]*src="([^"]+)"', re.S)
IMAGE_HREF_RE = re.compile(r'class="image"[^>]*href="([^"]+)"', re.S)
TITLE_RE = re.compile(r'header-anchor">#</a>\s*([^<]+)</h2>', re.S)
HREF_RE = re.compile(r'href="([^"]+)"', re.S)
TAG_RE = re.compile(r'<[^>]+>')


def strip_tags(html):
    if html is None:
        return ""
    return TAG_RE.sub("", html).strip()


def parse_seedog(html, cfg):
    """seedog.cc 的提取逻辑（verified）。返回 item 列表。"""
    base = cfg.get("base", "")
    items = []
    for block in COVER_RE.findall(html):
        poster = IMG_RE.search(block)
        poster = poster.group(1) if poster else ""

        detail = IMAGE_HREF_RE.search(block)
        detail_rel = detail.group(1) if detail else ""
        detail_abs = detail_rel if detail_rel.startswith("http") else base + detail_rel

        title_m = TITLE_RE.search(block)
        title = strip_tags(title_m.group(1)) if title_m else "(未知片名)"

        ul = UL_RE.search(block)
        meta = cats = douban_link = douban_rate = ""
        if ul:
            lis = LI_RE.findall(ul.group(1))
            # lis[0]=含 h2 标题; lis[1]=年份/类型/地区/语言/主演; lis[2]=分类; lis[3]=豆瓣
            if len(lis) > 1:
                meta = strip_tags(lis[1])
            if len(lis) > 2:
                cats = strip_tags(lis[2])
            if len(lis) > 3:
                douban = lis[3]
                dm = HREF_RE.search(douban)
                douban_link = dm.group(1) if dm else ""
                rm = re.search(r'>([^<]*)</a>', douban)
                douban_rate = rm.group(1).strip() if rm else ""

        rate = douban_rate if (douban_rate and douban_rate != "0") else "暂无"
        items.append({
            "poster": poster,
            "link": detail_abs,
            "title": title,
            "meta": meta,
            "cats": cats,
            "douban": douban_link,
            "douban_rate": douban_rate,
            "rate": rate,
        })
    return items


def parse_generic(html, cfg):
    """通用配置驱动解析：item_block 捕获条目块，fields 定义各字段正则。
    适用结构较规整的站点；字段支持 group / strip_tags / abs(补全绝对链接)。"""
    ib = re.compile(cfg["item_block"], re.S)
    field_cfgs = cfg.get("fields", {})
    base = cfg.get("base", "")
    items = []
    for block in ib.findall(html):
        item = {}
        for fname, fc in field_cfgs.items():
            flags = re.S | (re.I if fc.get("i") else 0)
            m = re.search(fc["pattern"], block, flags)
            val = ""
            if m:
                val = m.group(fc.get("group", 1))
                if fc.get("strip_tags"):
                    val = strip_tags(val)
                if fc.get("abs"):
                    fbase = fc.get("base") or base
                    val = val if val.startswith("http") else fbase + val
            item[fname] = val
        if "douban_rate" in item:
            item["rate"] = item["douban_rate"] if (item["douban_rate"] and item["douban_rate"] != "0") else "暂无"
        items.append(item)
    return items


# ===================== 通用 JSON 接口解析（适用返回 JSON 的列表接口，如 CCTV 栏目接口） =====================
_WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def to_rfc822(dt, tz="+0800"):
    """datetime → RSS pubDate 字符串（不依赖系统 locale，固定英文缩写）。"""
    return "%s, %02d %s %04d %02d:%02d:%02d %s" % (
        _WEEKDAYS[dt.weekday()], dt.day, _MONTHS[dt.month - 1], dt.year,
        dt.hour, dt.minute, dt.second, tz,
    )


def tz_offset(tz="+0800"):
    """把 "+0800" / "-0500" 这类时区串换算成秒偏移。"""
    sign = -1 if tz.startswith("-") else 1
    return sign * (int(tz[1:3]) * 3600 + int(tz[3:5]) * 60)


def ts_to_datetime(ts, tz="+0800"):
    """UTC 秒级 Unix 时间戳 → 指定时区的 datetime（naive）。非数字返回 None。
    接口给的 created_at 是秒级时间戳，与服务器本地时区无关，必须显式换算，
    否则在 UTC 的 CI 环境里会整体偏 8 小时。"""
    try:
        num = float(ts)
    except (TypeError, ValueError):
        return None
    utc = datetime.datetime.fromtimestamp(num, datetime.timezone.utc)
    return (utc + datetime.timedelta(seconds=tz_offset(tz))).replace(tzinfo=None)


def json_get(obj, path):
    """按 "data.list" / "data.list.0.title" 这种点号路径取嵌套值；取不到返回 None。"""
    cur = obj
    for seg in path.split("."):
        if isinstance(cur, list):
            try:
                cur = cur[int(seg)]
            except (ValueError, IndexError):
                return None
        elif isinstance(cur, dict):
            cur = cur.get(seg)
        else:
            return None
        if cur is None:
            return None
    return cur


def parse_json(text, cfg):
    """通用 JSON 接口解析：items_path 定位条目数组，fields 把 JSON 键映射成模板字段。
    字段选项：key(JSON 键，支持点号路径) / strip_tags / abs(相对链接补 base，可用字段级 base) /
             date(strptime 格式时间) / date_ts(秒级 Unix 时间戳)，二者均额外生成 pubDate。
    站点有 XHR/JSON 接口时优先用它，比正则解析 HTML 稳得多。"""
    try:
        data = json.loads(text)
    except ValueError:
        return []
    rows = json_get(data, cfg.get("items_path", "data.list"))
    if not isinstance(rows, list):
        return []
    base = cfg.get("base", "")
    tz = cfg.get("tz", "+0800")
    items = []
    for row in rows:
        item = {}
        for fname, fc in cfg.get("fields", {}).items():
            val = json_get(row, fc["key"])
            val = "" if val is None else str(val)
            if fc.get("strip_tags"):
                val = strip_tags(val)
            if fc.get("abs") and val and not val.startswith("http"):
                val = (fc.get("base") or base) + val
            item[fname] = val
            if fc.get("date") and val:
                try:
                    dt = datetime.datetime.strptime(val, fc["date"])
                    item["pubDate"] = to_rfc822(dt, tz)
                except ValueError:
                    item["pubDate"] = ""
            if fc.get("date_ts") and val:
                dt = ts_to_datetime(val, tz)
                item["pubDate"] = to_rfc822(dt, tz) if dt else ""
        item.setdefault("pubDate", "")
        items.append(item)
    return items


# ===================== 选股通（xuangutong.com.cn）专用解析 =====================
# 列表接口只给标题/栏目/时间；相关个股在每条的详情接口里，涨跌幅要另查行情接口。
def format_stock_line(stocks, quotes, max_n):
    """把 RelatedStocks 拼成一行："名称 代码 ±x.xx%"；超过 max_n 只时省略并注明总数。
    行情缺失时只显示名称与代码，不留空位。"""
    if not stocks:
        return "（本文未标注个股）"
    parts = []
    for s in stocks[:max_n]:
        name = (s.get("Name") or "").strip()
        symbol = (s.get("Symbol") or "").strip()
        rate = quotes.get(symbol)
        if rate is None:
            parts.append(("%s %s" % (name, symbol)).strip())
        else:
            parts.append(("%s %s %+.2f%%" % (name, symbol, rate)).strip())
    line = "、".join(parts)
    if len(stocks) > max_n:
        line += " 等 %d 只" % len(stocks)
    return line


def fetch_quotes(symbols, cfg):
    """批量取涨跌幅（px_change_rate，单位 %），返回 {代码: 涨跌幅}。
    一次请求查全部代码；未配置 market_url 或请求失败时返回空 dict，个股降级为只显示名称。"""
    url_tpl = cfg.get("market_url", "")
    uniq = list(dict.fromkeys(s for s in symbols if s))
    if not url_tpl or not uniq:
        return {}
    data = fetch_json(url_tpl.replace("{codes}", ",".join(uniq)), cfg, "行情")
    if not isinstance(data, dict):
        return {}
    payload = data.get("data") or {}
    fields = payload.get("fields") or []
    if "px_change_rate" not in fields:
        return {}
    idx = fields.index("px_change_rate")
    quotes = {}
    for symbol, row in (payload.get("snapshot") or {}).items():
        if isinstance(row, list) and idx < len(row):
            try:
                quotes[symbol] = float(row[idx])
            except (TypeError, ValueError):
                continue
    return quotes


def parse_xuangutong(text, cfg):
    """选股通「精选」专用解析：列表接口 → 逐条详情取相关个股与板块 → 批量行情取涨跌幅。
    列表接口 featured 本身不返回个股（未登录时 stocks 恒为空），详情接口才给。"""
    try:
        data = json.loads(text)
    except ValueError:
        return []
    rows = json_get(data, cfg.get("items_path", "data.messages"))
    if not isinstance(rows, list):
        return []
    if cfg.get("limit"):
        rows = rows[: cfg["limit"]]        # 先截断再逐条请求，不为不输出的条目白跑详情

    tz = cfg.get("tz", "+0800")
    link_base = cfg.get("link_base", "")
    detail_tpl = cfg.get("detail_url", "")
    max_n = cfg.get("max_stocks", 6)

    items, symbols = [], []
    for row in rows:
        mid = str(row.get("id") or "")
        if not mid:
            continue
        detail = (fetch_json(detail_tpl.replace("{id}", mid), cfg) if detail_tpl else None) or {}
        stocks = detail.get("RelatedStocks") or detail.get("AllRelatedStocks") or []
        symbols += [s.get("Symbol") for s in stocks if s.get("Symbol")]
        plates = [b.get("Name") for b in (detail.get("BkjInfos") or []) if b.get("Name")]

        meta = "栏目：" + ((row.get("main_subject") or {}).get("title") or "未分类").strip()
        if plates:
            meta += " · 板块：" + "、".join(plates[:3])

        dt = ts_to_datetime(row.get("created_at"), tz)
        items.append({
            "link": link_base + mid,
            "title": row.get("title") or "",
            "meta": meta,
            "stocks": "",
            "date": str(row.get("created_at") or ""),
            "pubDate": to_rfc822(dt, tz) if dt else "",
            "_stocks": stocks,
        })

    quotes = fetch_quotes(symbols, cfg)
    for it in items:
        it["stocks"] = format_stock_line(it.pop("_stocks"), quotes, max_n)
    if quotes:
        print("      行情已补全 %d 只个股" % len(quotes))
    return items


def filter_excluded(items, cfg):
    """按配置剔除条目：cfg.exclude = {"field": 字段名, "values": [命中值...]}。
    字段值包含任一 values 即丢弃（如 status 为「失效」的解析接口）。未配置则原样返回。"""
    rule = cfg.get("exclude")
    if not rule:
        return items
    field_name = rule.get("field", "")
    values = rule.get("values", [])
    kept = []
    for it in items:
        val = str(it.get(field_name, ""))
        if any(v in val for v in values):
            continue
        kept.append(it)
    return kept


PARSERS = {
    "seedog": parse_seedog,
    "generic": parse_generic,
    "json": parse_json,
    "xuangutong": parse_xuangutong,
}


# ===================== 网络与构建 =====================
def fetch(url, ua, timeout, headers=None):
    """urllib 直连取 HTML。headers 为源级自定义请求头（如 Cookie），值支持 ${VAR}
    引用环境变量；不传则维持原有行为。"""
    h = {"User-Agent": ua, "Accept-Language": "zh-CN,zh;q=0.9"}
    if headers:
        for k, v in headers.items():
            v = expand_env(v)
            if v:
                h[k] = v
    req = Request(url, headers=h)
    with urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    enc = resp.headers.get_content_charset() or "utf-8"
    try:
        return raw.decode(enc, errors="replace")
    except LookupError:
        return raw.decode("utf-8", errors="replace")


def fetch_json(url, cfg, label="详情"):
    """按源配置取 JSON（沿用源级 UA 与请求头）。失败返回 None 并打印告警，不抛异常——
    逐条补全属于「锦上添花」，单条失败不能让整源降级为空。"""
    try:
        text = fetch(url, cfg.get("_ua", "Mozilla/5.0"), cfg.get("_timeout", 20),
                     cfg.get("headers"))
        return json.loads(text)
    except Exception as e:
        print("      ⚠️  %s请求失败（%s）：%s" % (label, url, e))
        return None


def fetch_browser(url, ua, timeout, max_wait=40, wait_selector=None, settle=5, headless=True):
    """用 Playwright 浏览器跑 JS 通过反爬挑战（cdndefend / Cloudflare 等），返回渲染后的真实 HTML。
    仅在源配置 fetch:"browser" 时调用；playwright 未安装或抓取失败会抛异常，由上层捕获后跳过该源。

    wait_selector: 挑战解除后，再等待该 CSS 选择器出现（SPA 站点用它确认内容已渲染）。
    settle: 额外稳定等待秒数，确保异步数据写入 DOM。
    headless: 默认无头；CI 出口 IP 被 Cloudflare 挑战时可配 false，配合 Xvfb 使用有头浏览器。
    """
    import time
    from playwright.sync_api import sync_playwright

    html = ""
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=headless,
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
        )
        ctx = browser.new_context(
            user_agent=ua,
            locale="zh-CN",
            viewport={"width": 1280, "height": 800},
        )
        page = ctx.new_page()
        # 抹掉 webdriver 特征，降低被识别为自动化的概率
        page.add_init_script(
            "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"
        )
        page.goto(url, wait_until="domcontentloaded", timeout=timeout * 1000)
        # 轮询等待挑战解除（JS 算力挑战通常需要几秒）
        deadline = time.time() + max_wait
        while time.time() < deadline:
            html = page.content()
            low = html.lower()
            if not any(m in low for m in CHALLENGE_MARKERS):
                break
            time.sleep(2)
        # SPA 站点：等内容选择器出现 + 稳定时间，否则拿到的是空壳
        if wait_selector:
            try:
                page.wait_for_selector(wait_selector, timeout=timeout * 1000)
            except Exception:
                pass
        if settle:
            time.sleep(settle)
        html = page.content()
        browser.close()
    return html


def fetch_cookie_via_browser(cfg, ua, timeout):
    """用浏览器过一次 JS 挑战，取回指定名称的 cookie（"name=value"）。
    仅在 cookie 失效自愈时调用；playwright 缺失或取不到则返回 None，不抛异常。"""
    import time
    name = cfg.get("cookie_name", "")
    wait = cfg.get("cookie_wait", 4)
    value = ""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("      ⚠️  未安装 playwright，无法刷新 cookie。")
        return None
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            )
            ctx = browser.new_context(user_agent=ua, locale="zh-CN")
            page = ctx.new_page()
            page.goto(cfg["url"], wait_until="domcontentloaded", timeout=timeout * 1000)
            time.sleep(wait)
            for c in ctx.cookies():
                if c["name"] == name:
                    value = c["value"]
            browser.close()
    except Exception as e:
        print("      ⚠️  浏览器刷新 cookie 失败：%s" % e)
        return None
    if not value:
        print("      ⚠️  浏览器未取到 cookie：%s" % name)
        return None
    return "%s=%s" % (name, value)


def is_usable(html, parser, cfg):
    """直连结果是否可用：不含反爬挑战特征，且能解析出条目。"""
    if any(m in html.lower() for m in CHALLENGE_MARKERS):
        return False
    return bool(parser(html, cfg))


def fetch_document(cfg, ua, timeout, parser):
    """按源配置取回页面 HTML。
    普通源：带自定义请求头直连（异常照旧抛出，交给上层跳过）。
    配置了 cookie_recovery 的源：直连失败（如 850 挑战）或结果无效（挑战页 / 解析 0 条）时，
    自动用浏览器刷新 cookie 后重连一次，实现自愈。"""
    if cfg.get("fetch") == "browser":
        return fetch_browser(
            cfg["url"], ua, timeout,
            max_wait=cfg.get("max_wait", 40),
            wait_selector=cfg.get("wait_selector"),
            settle=cfg.get("settle", 5),
            headless=cfg.get("headless", True),
        )

    headers = cfg.get("headers")
    if headers:
        missing = []
        for v in headers.values():
            missing += [n for n in re.findall(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}", str(v))
                        if not os.environ.get(n)]
        if missing:
            print("      ⚠️  环境变量未设置：%s（对应请求头将被省略）" % ", ".join(missing))

    html = ""
    error = None
    try:
        html = fetch(cfg["url"], ua, timeout, headers)
    except Exception as e:
        error = e

    if not cfg.get("cookie_recovery"):
        if error:
            raise error
        return html
    if html and is_usable(html, parser, cfg):
        return html

    print("      ⚠️  直连结果无效（%s），尝试用浏览器刷新 cookie..." % (error or "挑战页或 0 条"))
    cookie = fetch_cookie_via_browser(cfg, ua, timeout)
    if not cookie:
        if error:
            raise error
        return html
    headers2 = dict(headers or {})
    headers2["Cookie"] = cookie
    html2 = fetch(cfg["url"], ua, timeout, headers2)
    print("      已用新 cookie 重连完成。")
    return html2


def build_rss(items, cfg):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    tpl = cfg.get("template", "<div>{title}<br>{link}</div>")
    parts = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0">', '  <channel>']
    parts.append('    <title>%s</title>' % escape(cfg["feed_title"]))
    parts.append('    <link>%s</link>' % escape(cfg.get("feed_link") or cfg.get("url", "")))
    parts.append('    <description>%s</description>' % escape(cfg.get("feed_desc", "")))
    parts.append('    <language>zh-CN</language>')
    parts.append('    <lastBuildDate>%s</lastBuildDate>' % now)
    parts.append('    <ttl>%d</ttl>' % cfg.get("ttl", 60))

    for it in items:
        desc = tpl.format(**{k: escape(str(v)) for k, v in it.items()})
        parts.append('    <item>')
        parts.append('      <title>%s</title>' % escape(it.get("title", "")))
        parts.append('      <link>%s</link>' % escape(it.get("link", "")))
        parts.append('      <guid>%s</guid>' % escape(it.get("link", "")))
        parts.append('      <description><![CDATA[%s]]></description>' % desc)
        if it.get("pubDate"):
            parts.append('      <pubDate>%s</pubDate>' % escape(it["pubDate"]))
        parts.append('    </item>')

    parts.append('  </channel>')
    parts.append('</rss>')
    return "\n".join(parts)


def process_source(cfg, ua, timeout):
    name = cfg["name"]
    print("\n=== 处理源：%s (%s) ===" % (name, cfg.get("url", "")))
    if cfg.get("enabled") is False:
        print("  ⏭️  已在配置中禁用（enabled:false），跳过。")
        return
    parser = PARSERS.get(cfg.get("parser", "generic"))
    if parser is None:
        print("  ❌ 未知 parser: %s，跳过。" % cfg.get("parser"))
        return

    if cfg.get("fetch") == "browser":
        print("  🌐 使用浏览器抓取（攻克 JS 挑战）...")
    elif cfg.get("headers"):
        print("  🔑 使用自定义请求头直连...")
    try:
        html = fetch_document(cfg, ua, timeout, parser)
    except Exception as e:
        print("::warning::%s 抓取失败：%s（跳过，保留旧 feed）" % (name, e))
        print("  ⚠️  抓取失败：%s（跳过，保留旧 feed）" % e)
        return

    low = html.lower()
    hits = [m for m in CHALLENGE_MARKERS if m in low]
    if hits:
        print("::warning::%s 命中反爬挑战页（%s），HTML %d 字符（跳过，保留旧 feed）"
              % (name, ", ".join(hits), len(html)))
        print("  ⚠️  命中反爬挑战页（如 cdndefend/Cloudflare），无法获取真实内容，跳过。")
        return

    # 注入 _ua/_timeout 供需要二次请求的解析器（如 xuangutong 的逐条详情）复用同一套网络参数
    items = parser(html, dict(cfg, _ua=ua, _timeout=timeout))
    raw_count = len(items)
    items = filter_excluded(items, cfg)
    if len(items) != raw_count:
        print("      已按 exclude 规则剔除 %d 条（保留 %d 条）" % (raw_count - len(items), len(items)))
    if cfg.get("limit"):
        items = items[: cfg["limit"]]
    print("      提取到 %d 条" % len(items))
    if not items:
        print("::warning::%s 提取到 0 条，HTML %d 字符（跳过，保留旧 feed）"
              % (name, len(html)))
        print("  ⚠️  未提取到条目（可能页面结构已变或被拦），跳过，保留旧 feed。")
        return

    rss = build_rss(items, cfg)
    out_path = os.path.join(REPO_ROOT, name + ".xml")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(rss)
    print("  ✅ 已写入 %s（%d 条）" % (out_path, len(items)))


def run_one(cfg, ua=None, timeout=None):
    """单源入口：供「一个信息源一个更新脚本」调用，只处理传入的 cfg。"""
    load_local_secrets()
    process_source(cfg, ua or cfg.get("ua", "Mozilla/5.0"),
                   timeout or cfg.get("timeout", 40))


def main():
    load_local_secrets()
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        conf = json.load(f)
    ua = conf.get("ua", "Mozilla/5.0")
    timeout = conf.get("timeout", 40)
    sources = conf.get("sources", [])
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    if only:
        sources = [c for c in sources if c.get("name") == only]
        if not sources:
            print("配置中未找到源：%s" % only)
            return
    print("读取配置：%d 个源" % len(sources))
    for cfg in sources:
        process_source(cfg, ua, timeout)
    print("\n全部源处理完毕。")


if __name__ == "__main__":
    main()
