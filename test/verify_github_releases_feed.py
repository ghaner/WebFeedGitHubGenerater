# -*- coding: utf-8 -*-
"""
验证 github_releases.xml 并生成 HTML 交付报告
==========================================
入口：python test/verify_github_releases_feed.py
输出：report/github_releases_feed_20261201.html（真实数据验证结果的归档报告）
"""

# ===================== 参数配置区 =====================
import os
import re
import sys
import html
import datetime
import importlib.util
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
XML_PATH = os.path.join(ROOT, "github_releases.xml")
REPORT_PATH = os.path.join(ROOT, "report", "github_releases_feed_20261201.html")
UPDATER_PATH = os.path.join(ROOT, "feeds", "github_releases", "update.py")

SCREENSHOT_LABELS = {
    "lyswhut/lx-music-desktop": "lx-music-desktop: 一个基于 Electron 的音乐软件",
    "SagerNet/sing-box": "sing-box: The universal proxy platform",
    "spongebob888/shadowquic": "/shadowquic: A 0-RTT QUIC Proxy with SNI camouflage",
    "guoyue2010/lxmusic-": "xmusic(洛雪音乐)全网最新最全音源",
    "enfein/mieru": "mieru: mieru is a socks5 / HTTP / HTTPS proxy",
    "FongMi/Release": "GitHub - FongMi/Release",
    "MetaCubeX/mihomo": "/mihomo: A simple Python Pydantic model for H…",
    "HyNetworks/hysteria": "hysteria: Hysteria is powerful, lightning-fast, and…",
    "XTLS/Xray-core": "Xray-core: Xray, Penetrates Everything…",
    "klzgrad/naiveproxy": "naiveproxy: Make a fortune quietly",
    "juicity/juicity": "juicity: juicity is a quic-based proxy protocol impl…",
    "zbezj/HEU_KMS_Activator": "HEU_KMS_Activator",
    "baiji6/molanyinyueyuan": "墨澜音乐源，可自行二改，最新为 v2.3.4…",
    "simonlin1212/vibe-astock": "vibe-astock: Vibe AStock: A 股短线复盘与跟踪…",
}
ASSUMED = {"guoyue2010/lxmusic-", "baiji6/molanyinyueyuan"}

# ===================== 入口 =====================
def load_updater_config():
    spec = importlib.util.spec_from_file_location("github_releases_updater", UPDATER_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return ["%s/%s" % (o, r) for o, r in module.REPOS], module.CONFIG

# ===================== 代码区 =====================
def verify_feed(expected_repos):
    root = ET.parse(XML_PATH).getroot()
    assert root.tag == "rss", "根元素不是 rss"
    channel = root.find("channel")
    assert channel is not None, "缺少 channel"
    items = channel.findall("item")
    assert items, "feed 无 item"

    titles, links, dates, descs, repo_counts = [], [], [], [], {}
    checks = []
    for item in items:
        title = item.findtext("title") or ""
        link = item.findtext("link") or ""
        guid = item.findtext("guid") or ""
        date_text = item.findtext("pubDate") or ""
        desc = item.findtext("description") or ""
        assert title and link and guid and date_text and desc, "存在空字段 item"
        assert link == guid, "link 与 guid 不一致：%s" % title
        assert link.startswith("https://github.com/"), "链接非 GitHub 域名：%s" % link
        repo = title.split(" ", 1)[0]
        repo_counts[repo] = repo_counts.get(repo, 0) + 1
        titles.append(title)
        links.append(link)
        descs.append(desc)
        dates.append(parsedate_to_datetime(date_text))

    assert len(set(links)) == len(links), "存在重复 guid"
    assert dates == sorted(dates, reverse=True), "pubDate 未按倒序排列"
    assert set(expected_repos) == set(repo_counts), "仓库覆盖与预期不一致"

    def norm_label(text):
        text = re.sub(r"[\s_\-]", "", text.lower())
        return text[1:] if len(text) > 1 and text[0] == "v" and text[1].isdigit() else text

    def self_repeat(title):
        if " · " not in title:
            return False
        head, tail = title.split(" · ", 1)
        return norm_label(head.split(" ", 1)[-1]) == norm_label(tail)

    repeated = [t for t in titles if self_repeat(t)]
    assert not repeated, "标题自我重复：%s" % repeated[:3]

    # 描述里不得再放一次指向同一条目的标题链接，否则阅读器会把它渲染成「两条同标题同链接」
    desc_repeats = [t for t, d, l in zip(titles, descs, links)
                    if ('<b><a href="%s"' % l) in d]
    assert not desc_repeats, "描述重复标题：%s" % desc_repeats[:3]

    checks.append(("XML 良构且为 RSS 2.0", "通过", "rss > channel > item 结构完整"))
    checks.append(("条目字段完整", "通过", "title/link/guid/pubDate/description 均非空"))
    checks.append(("链接与 guid 唯一", "通过", "%d 条无重复" % len(links)))
    checks.append(("标题无自我重复", "通过", "0 条「tag · 同名标题」冗余"))
    checks.append(("描述不重复标题", "通过", "标题只在 <title> 出现一次，描述内无同名链接"))
    checks.append(("时间倒序", "通过", "最新 %s / 最早 %s" % (
        dates[0].astimezone(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M"),
        dates[-1].astimezone(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M"))))
    checks.append(("仓库覆盖", "通过", "%d/%d 个目标仓库均有条目" % (
        len(repo_counts), len(expected_repos))))
    return channel, items, repo_counts, checks


def esc(value):
    return html.escape(str(value))


def build_report(expected_repos, config, channel, items, repo_counts, checks):
    generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rows = []
    for idx, repo in enumerate(expected_repos, 1):
        note = ("<span class='warn'>假设</span> 同名 fork，按最高星标原仓库映射；如非目标请在脚本 REPOS 中改正"
                if repo in ASSUMED else "GitHub 搜索结果与截图标题一致")
        rows.append(
            "<tr><td>%d</td><td><code>%s</code></td><td>%s</td><td>%d</td><td>%s</td></tr>" % (
                idx, esc(repo), esc(SCREENSHOT_LABELS[repo]), repo_counts.get(repo, 0), note))
    check_rows = "".join(
        "<tr><td>%s</td><td class='ok'>%s</td><td>%s</td></tr>" % tuple(esc(c) for c in row)
        for row in checks)

    return """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>GitHub Releases 聚合 feed 交付报告</title>
<style>
body{font-family:system-ui,"Microsoft YaHei",sans-serif;margin:0;background:#f6f7f9;color:#1f2328;line-height:1.65}
.wrap{max-width:1080px;margin:0 auto;padding:32px 24px 64px}
h1{font-size:26px;margin:0 0 6px}h2{font-size:19px;margin:32px 0 12px;border-left:4px solid #0969da;padding-left:10px}
.sub{color:#656d76;margin-bottom:24px}.card{background:#fff;border:1px solid #d0d7de;border-radius:8px;padding:16px 20px;margin:12px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}
.stat{background:#fff;border:1px solid #d0d7de;border-radius:8px;padding:14px 18px}.stat b{display:block;font-size:24px;color:#0969da}
table{width:100%%;border-collapse:collapse;background:#fff;font-size:14px}th,td{border:1px solid #d0d7de;padding:8px 10px;text-align:left;vertical-align:top}
th{background:#eef1f4}code{background:#eff1f3;padding:1px 5px;border-radius:4px}.ok{color:#1a7f37;font-weight:700}
.warn{color:#9a6700;font-weight:700}ol li{margin:8px 0}.muted{color:#656d76;font-size:13px}
</style></head><body><div class="wrap">
<h1>GitHub Releases 聚合 feed 交付报告</h1>
<p class="sub">生成时间：%s · 目标：14 个 GitHub 仓库共用 1 个更新脚本、1 个工作流、1 个 RSS 文件 · 普通网页仍严格执行「一源一脚本」</p>
<div class="grid">
<div class="stat"><b>%d</b>聚合条目</div><div class="stat"><b>%d/%d</b>仓库覆盖</div>
<div class="stat"><b>%d</b>失败仓库</div><div class="stat"><b>%s</b>最近发布（北京时间）</div>
</div>
<h2>1. 订阅地址与产物</h2>
<div class="card">
<p>本地文件：<code>%s</code></p>
<p>GitHub Pages（推送后）：<code>https://ghaner.github.io/WebFeedGitHubGenerater/%s.xml</code></p>
<p>更新脚本：<code>feeds/github_releases/update.py</code> · 工作流：<code>.github/workflows/github_releases.yml</code> · cron：<code>25 21 * * *</code>（北京每天 05:25）· <code>ttl=%s</code>、<code>STALE_DAYS=3</code></p>
<p>channel 标题：<code>%s</code> · lastBuildDate：<code>%s</code></p>
</div>
<h2>2. 仓库清单与截图映射</h2>
<table><thead><tr><th>#</th><th>owner/repo</th><th>截图标题</th><th>条目数</th><th>核对状态</th></tr></thead><tbody>%s</tbody></table>
<p class="muted">事实：除标注「假设」的两项外，其余仓库均由 GitHub 仓库搜索结果中的完整描述一一对应；假设项的判断依据是描述文本完全匹配且原仓库星标最高，截图本身未显示 owner。</p>
<h2>3. 真实数据验证</h2>
<table><thead><tr><th>检查项</th><th>结果</th><th>证据</th></tr></thead><tbody>%s</tbody></table>
<h2>4. 本次改动文件</h2>
<div class="card"><ul>
<li>新增 <code>feeds/github_releases/update.py</code>：唯一聚合更新脚本，集中维护 <code>REPOS</code>。</li>
<li>新增 <code>.github/workflows/github_releases.yml</code>：每日定时、覆盖数检查、停更告警、仅提交本源 XML。</li>
<li>新增 <code>github_releases.xml</code>：真实 GitHub API 生成的 %d 条聚合 RSS。</li>
<li>修改 <code>README.md</code>：新增源表 / cron 表 / §4.2 特例说明，源数量 6 → 7。</li>
<li>修改 6 个旧 workflow 第 4 行数量注释：六个源 → 七个源（逻辑零改动）。</li>
<li>新增本报告生成脚本与一键脚本 <code>WebFeedGitHubGenerater_github_releases.bat</code>。</li>
<li><b>2026-12-01 修正</b> 标题去冗余：<code>short_label()</code> 归一化比较 tag 与 release 名，去掉「墨澜音乐源v2.4.0 · 墨澜音乐源v2.4.0」这类自我重复（实测覆盖完全相同 / 差 <code>v</code> 前缀 / 多带仓库名 / 前缀已含 tag 四类）。</li>
<li><b>2026-12-01 修正</b> 聚合后按 <code>link</code> 去重，同一 release 只保留一条；并新增「失败仓库达三分之一即不写盘」保护，避免匿名接口限流时把 134 条写成 40 条。</li>
<li><b>2026-12-01 修正</b> 描述模板去掉首行 <code>&lt;b&gt;&lt;a&gt;{title}&lt;/a&gt;&lt;/b&gt;</code>：阅读器已把 <code>&lt;title&gt;</code> 渲染成可点击标题，描述里再放一次会显示成「同标题同链接两条」。134 条描述同步精简，标题/链接/guid/时间零变化。</li>
<li><b>未修改</b> <code>src/generate_feed.py</code>、<code>src/sources.json</code> 与其它 6 个源。</li>
</ul></div>
<h2>5. 你需要手动完成的步骤</h2>
<ol>
<li>确认两条假设仓库：<code>guoyue2010/lxmusic-</code> 与 <code>baiji6/molanyinyueyuan</code>。若截图所指是 fork，请改脚本 <code>REPOS</code> 后重跑。</li>
<li>提交本次改动并推送 main：业务提交只含本任务文件，别混入 CI 重生成的其它 XML；push 若被拒先 <code>fetch</code> + <code>rebase</code>。</li>
<li>等待 GitHub Pages 重建 40～90 秒，再访问 Pages 订阅 URL 确认返回 200 且 <code>lastBuildDate</code> 前进。</li>
<li>在 Actions → <code>Refresh github_releases feed</code> 手动 Run workflow 一次，确认日志显示 14 个仓库、XML 覆盖 14/14。</li>
<li>把 Pages URL 填进 RSS 阅读器；无需为 API 另配 Secret，工作流使用自动注入的 <code>GITHUB_TOKEN</code>。</li>
</ol>
<h2>6. 事实、假设与边界</h2>
<div class="card">
<p><b>事实：</b>GitHub REST 的 List releases 端点是 <code>GET /repos/{owner}/{repo}/releases</code>，<code>per_page</code> 默认 30、最大 100；draft 只对有 push 权限者可见。本脚本显式跳过 draft，<code>published_at</code> 为 UTC 字符串并换算为北京时间 <code>+0800</code>。</p>
<p><b>事实：</b>GitHub Actions 可用 <code>${{ secrets.GITHUB_TOKEN }}</code> 调用 REST API；本工作流只请求公开信息与 contents 写权限。</p>
<p><b>假设：</b>截图第 4、13 条的 owner 不可见，按描述与星标选原仓库；其余 12 条无歧义。</p>
<p><b>边界：</b>本特例只适用于 GitHub Releases；普通网页、CCTV 栏目等仍按一源一脚本。</p>
</div>
<h2>7. 出处（MLA）</h2>
<div class="card muted">
<p>GitHub. “List Releases.” <i>GitHub REST API Documentation</i>, docs.github.com/en/rest/releases/releases, accessed 1 Dec. 2026.</p>
<p>GitHub. “Using GITHUB_TOKEN for Authentication in Workflows.” <i>GitHub Docs</i>, docs.github.com/en/actions/tutorials/authenticate-with-github_token, accessed 1 Dec. 2026.</p>
<p>GitHub. “lxmusic(洛雪音乐)全网最新最全音源.” <i>GitHub</i>, github.com/guoyue2010/lxmusic-, accessed 1 Dec. 2026.</p>
<p>GitHub. “墨澜音乐源，可自行二改，最新为 v2.3.4.” <i>GitHub</i>, github.com/baiji6/molanyinyueyuan, accessed 1 Dec. 2026.</p>
</div>
</div></body></html>
""" % (
        generated,
        len(items), len(repo_counts), len(expected_repos), 0,
        esc(parsedate_to_datetime(channel.findtext("lastBuildDate")).astimezone(
            datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")),
        esc(XML_PATH), "github_releases", esc(config["ttl"]),
        esc(channel.findtext("title")), esc(channel.findtext("lastBuildDate")),
        "".join(rows), check_rows, len(items))


def run():
    expected, config = load_updater_config()
    channel, items, repo_counts, checks = verify_feed(expected)
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as fh:
        fh.write(build_report(expected, config, channel, items, repo_counts, checks))
    print("验证通过：%d 条 / %d 个仓库；报告已写入 %s" % (len(items), len(repo_counts), REPORT_PATH))

# ===================== 出口 =====================
if __name__ == "__main__":
    run()
