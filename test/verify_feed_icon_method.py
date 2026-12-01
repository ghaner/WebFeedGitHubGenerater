# -*- coding: utf-8 -*-
"""
feed 图标方法论验证脚本
==========================================
用途：验证 skill 的 references/feed_icon.md 与 assets/probe_favicon.py 在真实站点上成立，
      并验证「插入 <image> 不改变任何条目」这条硬约束。
用法：python test/verify_feed_icon_method.py
输出：逐项 [OK]/[FAIL]；退出码 0=全通过、1=有失败。
说明：只读项目现有 XML，在内存中插入 <image> 后校验，绝不写盘、不改生成器、不改任何 feed。
"""

# ===================== 依赖 =====================
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

# ===================== 参数配置区 =====================
SKILL_DIR = r"C:\Users\ICEBuddha\.workbuddy\skills\WebFeedGitHubGenerater"
REPO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROBE = os.path.join(SKILL_DIR, "assets", "probe_favicon.py")
FEED_XML = os.path.join(REPO_DIR, "cctv_bjjt.xml")

# 5 个活跃源落在 2 个页面域；按域取代表页，CCTV 两个栏目页都测以验证同域一致性
PAGES = [
    ("cctv_bjjt", "https://tv.cctv.com/lm/bjjt/index.shtml"),
    ("cctv_jkzl", "https://tv.cctv.com/lm/jkzl/index.shtml"),
    ("yszzq_web", "https://www.yszzq.com/ziyuan/web/19_0_0_0_newstime_0.html"),
]
# 反例：JSON 接口域不是用户访问的页面域
COUNTER = ("https://api.cntv.cn/NewVideo/getVideoListByColumn?id=TOPC1451557052519584"
           "&n=50&sort=desc&p=1&d=&mode=0&serviceId=tvcctv")


# ===================== 入口 =====================
def main():
    """跑探测工具 + 内存往返校验；返回退出码。"""
    checks = []

    def ck(label, ok):
        checks.append((label, bool(ok)))

    print("=== 1. 运行 skill 探测工具（真实站点 + 接口域反例）===")
    out = run_probe()
    blocks = split_blocks(out)
    ck("探测工具文件存在", os.path.isfile(PROBE))
    ck("探测工具输出非空", len(out) > 200)
    ck("4 个探查块齐全", len(blocks) == len(PAGES) + 1)
    for line in out.splitlines():
        if any(k in line for k in ("TAG_ICON:", "RSS2_IMAGE:", "RECOMMENDED:")):
            print("  " + line.strip())

    print("\n=== 2. 三个页面域的标签图标 ===")
    for name, url in PAGES:
        body = blocks.get(url, "")
        tag = field(body, "TAG_ICON")
        rss2 = field(body, "RSS2_IMAGE")
        ck("%s 有探查块" % name, bool(body))
        ck("%s TAG_ICON 为绝对 https URL" % name, tag.startswith("https://"))
        ck("%s 图标取自页面域，非接口域/图片 CDN" % name,
           tag.startswith("https://tv.cctv.com/") or tag.startswith("https://www.yszzq.com/"))
        ck("%s 标签图标 HTTP 200" % name, "favicon.ico -> 200" in body)
        ck("%s 如实记录 ICO 规范冲突（RSS2_IMAGE=无）" % name, rss2 == "（无）")

    print("\n=== 3. 接口域反例 ===")
    cb = blocks.get(COUNTER, "")
    ck("反例有探查块", bool(cb))
    ck("反例输出「接口域」警告", "接口域" in cb)
    ck("反例 TAG_ICON 为（无）", field(cb, "TAG_ICON") == "（无）")
    ck("反例建议省略 <image>", "RECOMMENDED: （无）" in cb)

    print("\n=== 4. 内存往返：插入 <image> 不改变条目 ===")
    icon_url = field(blocks.get(PAGES[0][1], ""), "TAG_ICON")
    ck("取到 cctv_bjjt 的 TAG_ICON", icon_url.startswith("https://"))
    if not icon_url.startswith("https://") or not os.path.isfile(FEED_XML):
        print("  前置条件缺失，跳过往返校验")
    else:
        root = ET.parse(FEED_XML).getroot()
        ch = root.find("channel")
        before_items = items_sig(root)
        before_meta = {k: ch.findtext(k) for k in ("title", "link", "description", "lastBuildDate", "ttl")}
        ck("现有 cctv_bjjt.xml 不含 <image>（省略路线基线）", ch.find("image") is None)
        ck("现有 feed 为 50 条", len(before_items) == 50)

        img = ET.Element("image")
        ET.SubElement(img, "url").text = icon_url
        ET.SubElement(img, "title").text = ch.findtext("title")
        ET.SubElement(img, "link").text = ch.findtext("link")
        ttl = ch.find("ttl")
        ch.insert(list(ch).index(ttl) + 1, img)   # 放在 <ttl> 之后、item 之前

        text = ET.tostring(root, encoding="unicode")
        try:
            r2 = ET.fromstring(text)
            wellformed = True
        except ET.ParseError:
            r2, wellformed = None, False
        ck("插入 <image> 后 XML 良构", wellformed)
        if wellformed:
            c2, i2 = r2.find("channel"), r2.find("channel").find("image")
            ck("<image> 三必需子元素齐全", i2 is not None and
               all(i2.findtext(k) for k in ("url", "title", "link")))
            ck("<image><url> 绝对且等于 TAG_ICON",
               (i2.findtext("url") or "").startswith("https://") and i2.findtext("url") == icon_url)
            ck("<image><title> 与 channel.title 一致", i2.findtext("title") == c2.findtext("title"))
            ck("<image><link> 与 channel.link 一致", i2.findtext("link") == c2.findtext("link"))
            ck("<image> 未写超限 width/height",
               i2.find("width") is None and i2.find("height") is None)
            ck("插入前后 50 条 item 完全一致", items_sig(r2) == before_items)
            ck("插入前后 channel 元数据未变",
               {k: c2.findtext(k) for k in before_meta} == before_meta)

    print("\n=== 汇总 ===")
    for label, ok in checks:
        print("  [%s] %s" % ("OK" if ok else "FAIL", label))
    failed = [c for c in checks if not c[1]]
    print("  共 %d 项检查，通过 %d，失败 %d" % (len(checks), len(checks) - len(failed), len(failed)))
    return 1 if failed else 0


# ===================== 代码区 =====================

def run_probe():
    """调用 skill 的 favicon 探测工具，返回其 stdout。"""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    proc = subprocess.run([sys.executable, PROBE] + [u for _, u in PAGES] + [COUNTER],
                          cwd=SKILL_DIR, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=300)
    return proc.stdout


def split_blocks(out):
    """按 === <url> === 把工具输出切成 {url: body}。"""
    parts = re.split(r"\n=== (.+?) ===\n", out)
    return {parts[i].strip(): parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def field(body, name):
    """提取 TAG_ICON / RSS2_IMAGE / RECOMMENDED 行的值。"""
    m = re.search(r"^\s*%s:\s*(.+)$" % re.escape(name), body, re.M)
    return m.group(1).strip() if m else ""


def items_sig(root):
    """item 的内容签名，用于比对插入 <image> 前后是否完全一致。"""
    return [tuple((c.tag, c.text or "") for c in it)
            for it in root.find("channel").findall("item")]


# ===================== 出口 =====================
if __name__ == "__main__":
    sys.exit(main())
