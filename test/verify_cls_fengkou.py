# -*- coding: utf-8 -*-
"""
代码块名称: 财联社「今日风口」订阅源交付校验
主要功能: 对已生成的 cls_fengkou.xml、单源脚本、工作流、配置做一次性复验——
          XML 良构与 channel 元信息、条目字段与链接规范、pubDate 时区、
          描述卡片不得自我重复标题、cron 频率与北京时间换算是否与需求一致。
          只读校验，不改任何文件。

代码块入口: python test/verify_cls_fengkou.py
参数配置区: 下方 EXPECT_* 常量
代码块出口: 退出码 0=全部通过；1=存在失败项
"""

# ============ 参数配置区 ============

import os
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED_NAME = "cls_fengkou"
XML_PATH = os.path.join(ROOT, FEED_NAME + ".xml")
SCRIPT_PATH = os.path.join(ROOT, "feeds", FEED_NAME, "update.py")
WF_PATH = os.path.join(ROOT, ".github", "workflows", FEED_NAME + ".yml")
CFG_PATH = os.path.join(ROOT, "config", "feed_config.py")

EXPECT_TITLE = "财联社 · 今日风口"
EXPECT_TTL = "60"
EXPECT_CRON = "10 1-8 * * 1-5"
EXPECT_TIMES_BJ = ["09:10", "10:10", "11:10", "12:10",
                   "13:10", "14:10", "15:10", "16:10"]
LINK_RGX = re.compile(r"^https://www\.cls\.cn/subject/\d+$")
TZ8 = timezone(timedelta(hours=8))

results = []

# ============ 代码区 ============


def check(label, ok, detail=""):
    results.append((label, bool(ok), detail))
    print("  %s %s%s" % ("PASS" if ok else "FAIL", label,
                        ("  <- " + detail) if detail and not ok else ""))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def check_channel(ch):
    check("channel/title 正确", (ch.findtext("title") or "") == EXPECT_TITLE,
          ch.findtext("title"))
    link = ch.findtext("link") or ""
    check("channel/link 指向来源站", link.startswith("https://www.cls.cn"), link)
    check("channel/ttl=60（阅读器每小时回查）",
          (ch.findtext("ttl") or "") == EXPECT_TTL, ch.findtext("ttl"))
    desc = ch.findtext("description") or ""
    check("description 说明频率与内容", "今日风口" in desc and "每小时" in desc, desc[:60])
    stamp = ch.findtext("lastBuildDate")
    try:
        dt = parsedate_to_datetime(stamp)
        check("lastBuildDate 可解析且带 +0000",
              dt.tzinfo is not None and stamp.endswith("+0000"), stamp)
    except Exception as e:
        check("lastBuildDate 可解析且带 +0000", False, str(e))


def check_items(ch):
    items = ch.findall("item")
    check("条目数 1~10（接口固定给 3 个风口）", 1 <= len(items) <= 10, len(items))
    names = []
    for it in items:
        t = it.findtext("title") or ""
        l = it.findtext("link") or ""
        g = it.findtext("guid") or ""
        d = it.findtext("description") or ""
        p = it.findtext("pubDate") or ""
        tag = t or l or "(无标题条目)"
        check("[%s] title 有【今日风口】前缀" % tag[:14], t.startswith("【今日风口】"), t)
        check("[%s] link 形如 /subject/<id>" % tag[:14], bool(LINK_RGX.match(l)), l)
        check("[%s] guid 与 link 一致" % tag[:14], g == l, g)
        check("[%s] 描述含驱动逻辑" % tag[:14], "驱动" in d, d[:40])
        check("[%s] 描述含关注度" % tag[:14], "关注度" in d, d[:40])
        # 阅读器把 <title> 渲染成标题，描述里若再出现同名锚点会显示成重复两行
        bare = t.replace("【今日风口】", "")
        check("[%s] 描述未自我重复标题" % tag[:14],
              (">%s<" % bare) not in d and (">%s<" % t) not in d, bare)
        try:
            dt = parsedate_to_datetime(p)
            check("[%s] pubDate 为 +0800 且当日 09:00" % tag[:14],
                  dt.utcoffset() == timedelta(hours=8) and
                  dt.strftime("%H:%M") == "09:00", p)
        except Exception as e:
            check("[%s] pubDate 可解析" % tag[:14], False, str(e))
        names.append(bare)
    check("三个题材名互不相同", len(set(names)) == len(names), names)


def check_cron(wf, cfg):
    m = re.search(r'cron:\s*"([^"]+)"', wf)
    cron = m.group(1) if m else ""
    check("工作流 cron 与预期一致", cron == EXPECT_CRON, cron)
    parts = cron.split()
    check("cron 为 5 段", len(parts) == 5, cron)
    minute, hours, dom, month, dow = parts
    check("分钟避开 :00 整点", minute not in ("0", "00"), minute)
    lo, hi = hours.split("-")
    utc_hours = list(range(int(lo), int(hi) + 1))
    bj = ["%02d:%02d" % ((h + 8) % 24, int(minute)) for h in utc_hours]
    check("每天 8 次触发", len(utc_hours) == 8, len(utc_hours))
    check("北京时间 09:10-16:10 每小时", bj == EXPECT_TIMES_BJ, bj)
    check("仅周一到周五（A股交易日）", dow == "1-5", dow)
    check("dom/month 为通配符", dom == "*" and month == "*", "%s %s" % (dom, month))
    check("配置 CRON_UTC 与工作流一致",
          re.search(r'CRON_UTC\s*=\s*"%s"' % re.escape(EXPECT_CRON), cfg) is not None)
    check("STALE_DAYS=3（周五收盘到周一开盘约 2.7 天）",
          re.search(r'STALE_DAYS:\s*3\b', wf) is not None)
    check("工作流不装 Playwright（本源接口直连）",
          "playwright install" not in wf.lower() and "playwright_" not in wf.lower())
    check("工作流只提交本源 XML",
          ('git add -- "${FEED_NAME}.xml"' in wf) and ("*.xml" not in wf.split("git add")[1][:80]))


def check_script(script, cfg):
    check("脚本调共享引擎 run_one", "gf.run_one(" in script)
    check("脚本每次现取 buildId、不写死", "fetch_build_id" in script and
          re.search(r'API_BUILD_ID_SAMPLE', cfg) is not None)
    check("脚本支持降级到首页 HTML", "降级" in script)
    ids = re.findall(r'API_BUILD_ID_SAMPLE\s*=\s*"([^"]+)"', cfg)
    if ids:
        check("写死的 buildId 示例未进入 XML", ids[0] not in read(XML_PATH))
    check("0 条时不覆盖已发布 XML", "保留上一份 feed" in script)
    check("无实质变化时不重写文件", "same_content" in script)


def main():
    for p in (XML_PATH, SCRIPT_PATH, WF_PATH, CFG_PATH):
        if not os.path.exists(p):
            print("!! 缺少文件:", p)
            return 1

    root = ET.parse(XML_PATH).getroot()
    check("XML 良构且根元素为 rss", root.tag == "rss")
    check("rss version=2.0", root.get("version") == "2.0", root.get("version"))
    ch = root.find("channel")
    check("存在 channel", ch is not None)
    if ch is None:
        return 1

    check_channel(ch)
    check_items(ch)
    wf, cfg, script = read(WF_PATH), read(CFG_PATH), read(SCRIPT_PATH)
    check_cron(wf, cfg)
    check_script(script, cfg)

    bad = [r for r in results if not r[1]]
    print("\n%d 项检查，%d 通过，%d 失败" % (len(results), len(results) - len(bad), len(bad)))
    return 0 if not bad else 1

# ============ 出口 ============


if __name__ == "__main__":
    sys.exit(main())
