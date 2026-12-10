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
    ("hiddify", "Hiddify-Manager"),
    ("xifangczy", "cat-catch"),    
    ("nilaoda", "N_m3u8DL-RE"),   
    ("mediago-dev", "mediago"),       
    ("KaringX", "clashmi"),
    ("xiazheteng8", "GitHubDesktop-ZH"),
]

CONFIG = {
    "name": FEED_NAME,
    # 标题不写仓库数量：后续新增仓库不必改标题，避免订阅端名称频繁变动
    "feed_title": "GitHub Releases 更新聚合",
    "feed_desc": "按发布时间聚合多个 GitHub 仓库的最新 Releases；每个仓库取最新若干条，统一按北京时间排序。",
    "feed_link": "https://github.com/",
    "ttl": 60,
    "per_repo": 10,          # 每个仓库最多取几条 release
    "max_items": 140,        # 14 个仓库 × 每仓最多 10 条，确保每个仓库都能进入聚合 feed
    "include_prerelease": True,
    # 描述里不再重复标题：阅读器已把 <title> 渲染成可点击的条目标题，
    # 早期模板又在描述首行放了一次 <a>{title}</a>，视觉上是同标题同链接的「两条」。
    "template": (
        '<div style="font-family:sans-serif;line-height:1.6;">'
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


def short_label(tag, name, repo):
    """tag 与 release 标题语义相同时只保留一份，避免标题自我重复。

    实测四类冗余：完全相同（墨澜音乐源v2.4.0 · 墨澜音乐源v2.4.0）、
    只差 v 前缀（v2.12.7 · 2.12.7）、标题前多带仓库名（v26.11.9 · Xray-core v26.11.9）、
    前缀已是 tag 再接描述（v2.0.0 · v2.0.0 · 换到…）。
    只有确认重复才精简，其余一律保留原始标题。
    """
    if not name:
        return tag or "Release"
    if not tag:
        return name

    def norm(text):
        text = re.sub(r"[\s_\-·—:：]", "", text.lower())
        if len(text) > 1 and text[0] == "v" and text[1].isdigit():
            text = text[1:]
        return text

    tag_norm, name_norm = norm(tag), norm(name)
    if name_norm == tag_norm:
        return tag
    repo_norm = norm(repo)
    if repo_norm and name_norm.startswith(repo_norm) and norm(name_norm[len(repo_norm):]) == tag_norm:
        return tag
    tail = re.match(r"^%s\s*[·\-—:：]+\s*(.+)$" % re.escape(tag), name, re.I)
    if tail:
        return "%s · %s" % (tag, tail.group(1).strip())
    return "%s · %s" % (tag, name)


def release_to_item(owner, repo, row):
    """把一条 GitHub release 映射为 RSS item 字段；无发布时间的条目不输出。"""
    dt = parse_github_time(row.get("published_at") or "")
    if dt is None:
        return None
    tag = (row.get("tag_name") or "").strip()
    name = (row.get("name") or "").strip()
    label = short_label(tag, name, repo)
    title = "%s/%s %s" % (owner, repo, label)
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
    # 失败仓库达到三分之一（如未认证接口被限流、网络批量抖动）时，聚合结果会严重残缺；
    # 此时宁可保留旧 feed，也不要用残缺结果覆盖原本完整的 XML。
    if len(failed) * 3 >= len(repos):
        print("::warning::%d/%d 个仓库抓取失败，聚合结果不完整，跳过写盘，保留旧 feed。"
              % (len(failed), len(repos)))
        return
    items.sort(key=lambda it: it["_sort"], reverse=True)
    # 同一个 release 只保留一条：按发布页链接去重（已按时间倒序，先出现的是最新一条）。
    seen, unique = set(), []
    for it in items:
        if it["link"] in seen:
            continue
        seen.add(it["link"])
        unique.append(it)
    if len(unique) != len(items):
        print("  ℹ️ 按链接去重：%d → %d 条" % (len(items), len(unique)))
    for it in unique:
        it.pop("_sort", None)
    items = unique[:config["max_items"]]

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
