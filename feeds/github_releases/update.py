# -*- coding: utf-8 -*-
"""
GitHub Releases 聚合更新脚本（特例：一个脚本覆盖多个仓库）
==========================================
普通网页仍遵守「一源一脚本」；本脚本只针对 GitHub Releases：多个仓库共用一次抓取、一个 RSS 文件、一个工作流。
仓库列表在下方 REPOS 中集中维护，新增/删除仓库只改列表，不动共享引擎与其它源。
更新频率：每天北京时间 05:25（workflow: github_releases.yml）；频率不写在本脚本的抓取逻辑里。
用法：python feeds/github_releases/update.py
输出：<仓库根>/github_releases.xml（由共享引擎 build_rss 构建，GitHub Pages 提供订阅 URL）
"""

# ===================== 参数配置区（用户可修改项集中于此） =====================
FEED_NAME = "github_releases"

# 截图清单映射：owner/repo；前两条同名 fork 按原始高星仓库取值，详见交付报告。
REPOS = [
    ("lyswhut", "lx-music-desktop"),
    ("SagerNet", "sing-box"),
    ("spongebob888", "shadowquic"),
    ("guoyue2010", "lxmusic-"),
    ("enfein", "mieru"),
    ("FongMi", "Release"),
    ("MetaCubeX", "mihomo"),
    ("HyNetworks", "hysteria"),
    ("XTLS", "Xray-core"),
    ("klzgrad", "naiveproxy"),
    ("juicity", "juicity"),
    ("zbezj", "HEU_KMS_Activator"),
    ("baiji6", "molanyinyueyuan"),
    ("simonlin1212", "vibe-astock"),
]

CONFIG = {
    "name": FEED_NAME,
    "feed_title": "GitHub Releases 更新聚合（14 个仓库）",
    "feed_desc": "按发布时间聚合 14 个 GitHub 仓库的最新 Releases；每个仓库取最新若干条，统一按北京时间排序。",
    "feed_link": "https://github.com/",
    "ttl": 60,
    "per_repo": 10,          # 每个仓库最多取几条 release
    "max_items": 140,        # 14 个仓库 × 每仓最多 10 条，确保每个仓库都能进入聚合 feed
    "include_prerelease": True,
    "template": (
        '<div style="font-family:sans-serif;line-height:1.6;">'
        '<p style="margin:0 0 6px;"><b><a href="{link}" target="_blank">{title}</a></b></p>'
        '<p style="margin:0 0 6px;color:#888;">{flag} · 发布：{date} · 作者：{author} · 附件：{assets}</p>'
        '<div style="margin:0;color:#555;">{notes}</div></div>'
    ),
    "ua": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "timeout": 30,
}

# ===================== 入口 =====================
import os
import re
import sys
import json
import datetime
from urllib.request import Request, urlopen

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
import generate_feed  # noqa: E402

# ===================== 代码区 =====================
def parse_github_time(value):
    """GitHub API 的 published_at 是 UTC ISO 字符串；显式换算成北京时间用于 pubDate。"""
    if not value:
        return None
    text = value.split(".")[0].replace("Z", "")
    try:
        utc = datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%S").replace(
            tzinfo=datetime.timezone.utc)
    except ValueError:
        return None
    return (utc + datetime.timedelta(hours=8)).replace(tzinfo=None)


def fetch_releases(owner, repo, cfg, token):
    """读取单个仓库的 releases 数组；失败抛异常，由调用方跳过该仓库。"""
    url = "https://api.github.com/repos/%s/%s/releases?per_page=%d" % (
        owner, repo, cfg["per_repo"])
    headers = {
        "User-Agent": cfg["ua"],
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    with urlopen(Request(url, headers=headers), timeout=cfg["timeout"]) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if not isinstance(data, list):
        raise ValueError("接口未返回 releases 数组")
    return data


def release_to_item(owner, repo, row):
    """把一条 GitHub release 映射为 RSS item 字段；无发布时间的条目不输出。"""
    dt = parse_github_time(row.get("published_at") or "")
    if dt is None:
        return None
    tag = row.get("tag_name") or ""
    name = (row.get("name") or "").strip()
    title = "%s/%s %s · %s" % (owner, repo, tag, name or "Release")
    notes = re.sub(r"\s+", " ", row.get("body") or "").strip()[:600]
    author = ((row.get("author") or {}).get("login") or "").strip()
    return {
        "title": title,
        "link": row.get("html_url") or "",
        "repo": "%s/%s" % (owner, repo),
        "tag": tag,
        "date": generate_feed.to_rfc822(dt, "+0800"),
        "flag": "预发布" if row.get("prerelease") else "正式发布",
        "author": author or "未知",
        "assets": str(len(row.get("assets") or [])),
        "notes": notes or "（该版本未填写发布说明）",
        "pubDate": generate_feed.to_rfc822(dt, "+0800"),
        "_sort": dt.strftime("%Y%m%d%H%M%S"),
    }


def run(config, repos):
    """聚合所有仓库 releases，按发布时间倒序写入 github_releases.xml。"""
    generate_feed.load_local_secrets()
    token = (os.environ.get("GITHUB_TOKEN") or "").strip()
    items, failed = [], []
    for owner, repo in repos:
        try:
            rows = fetch_releases(owner, repo, config, token)
        except Exception as exc:
            print("::warning::%s/%s Releases 抓取失败：%s（跳过该仓库）" % (owner, repo, exc))
            failed.append("%s/%s" % (owner, repo))
            continue
        got = 0
        for row in rows:
            if row.get("draft") or (row.get("prerelease") and not config["include_prerelease"]):
                continue
            item = release_to_item(owner, repo, row)
            if item:
                items.append(item)
                got += 1
        print("  %s/%s：%d 条" % (owner, repo, got))

    if not items:
        print("::warning::所有仓库均未抓到 Releases，跳过写盘，保留旧 feed。")
        return
    items.sort(key=lambda it: it["_sort"], reverse=True)
    for it in items:
        it.pop("_sort", None)
    items = items[:config["max_items"]]

    rss = generate_feed.build_rss(items, config)
    out_path = os.path.join(generate_feed.REPO_ROOT, config["name"] + ".xml")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(rss)
    print("  ✅ 已写入 %s（%d 条，%d 个仓库失败）" % (out_path, len(items), len(failed)))
    if failed:
        print("::warning::以下仓库本次未抓取成功：%s" % ", ".join(failed))

# ===================== 出口 =====================
if __name__ == "__main__":
    run(CONFIG, REPOS)
