# -*- coding: utf-8 -*-
"""
一次性维护脚本：移除 baidu_realtime / baidu_internation_news 两源后的配置与文档同步
================================================================================
功能：
  1) 从 src/sources.json 精准切掉残留的 baidu_internation_news 配置块（保留 CRLF 与其余字段）
  2) 同步 README 中「6 个源」「百度两榜」「baidu_realtime.xml 示例」等过时表述
  3) 把 4 个保留工作流注释里的「六个源分散」改为「四个源分散」
入口：python test/remove_baidu_sources_20261129.py
出口：全部校验通过才写盘；任一规则未唯一命中即整体中止，不改动任何文件
"""

# ===================== 参数配置区 =====================
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCES_JSON = ROOT / "src" / "sources.json"
README = ROOT / "README.md"
LEFT_WORKFLOWS = ["cctv_jkzl", "yszzq", "yszzq_api", "yszzq_jiexi"]

# README 的逐条替换规则：(原文, 新文)。删行规则在下方追加换行符。
README_RULES = [
    (
        "| `baidu_internation_news` | https://top.baidu.com/board?tab=internation_news（接口：`top.baidu.com/api/board?tab=internation_news`） | `json`（已验证） | ✅ 正常，生成 `baidu_internation_news.xml`（**30 条**，采用「豆包新闻分析」内容模板：摘要、配图 + 6 个分析入口；直连无挑战） |",
        "| `baidu_internation_news` | https://top.baidu.com/board?tab=internation_news（接口：`top.baidu.com/api/board?tab=internation_news`） | `json` | 已移除（2026-11-29 用户删除脚本、工作流与 XML，不再恢复） |",
    ),
    (
        "| `baidu_realtime` | https://top.baidu.com/board?tab=realtime（接口：`top.baidu.com/api/board?tab=realtime`） | `json`（已验证） | ✅ 正常，生成 `baidu_realtime.xml`（**50 条**，采用「豆包新闻分析」内容模板；直连无挑战） |",
        "| `baidu_realtime` | https://top.baidu.com/board?tab=realtime（接口：`top.baidu.com/api/board?tab=realtime`） | `json` | 已移除（2026-11-29 用户删除脚本、工作流与 XML，不再恢复） |",
    ),
    (
        "，两个每小时榜取每小时 10 分与 40 分。任一小时最多 3 个触发点",
        "。任一小时最多 1 个触发点",
    ),
    (
        "> 表中只列仍在运行的 6 个源；`seedog` / `kkys14` / `xuangutong` 的脚本、工作流与 XML 已于 2026-11-29 移除",
        "> 表中只列仍在运行的 4 个源；`seedog` / `kkys14` / `xuangutong` / `baidu_internation_news` / `baidu_realtime` 的脚本、工作流与 XML 已于 2026-11-29 移除",
    ),
    ("> 六个源靠", "> 四个源靠"),
    (
        "当前用于 `baidu_internation_news` 与 `baidu_realtime`，两个源的 `update.py` 都在 `CONFIG` 里以 `template_name` 标注；",
        "曾用于 `baidu_internation_news` 与 `baidu_realtime`（两源已于 2026-11-29 移除，当前无活跃源使用本模板）；当时两个源的 `update.py` 都在 `CONFIG` 里以 `template_name` 标注；",
    ),
    ("（日更源 3 天、百度两个每小时源 1 天）", "（当前 4 个日更源均为 3 天）"),
    (
        "https://ghaner.github.io/WebFeedGitHubGenerater/baidu_realtime.xml",
        "https://ghaner.github.io/WebFeedGitHubGenerater/yszzq.xml",
    ),
    (
        "- 4 个日更源分别在北京时间 00:25 / 01:25 / 02:25 / 03:25 执行；百度国际榜每小时 10 分、百度实时榜每小时 40 分执行（UTC 分钟换算北京时间不变）。具体 cron 见第二章表格。",
        "- 4 个日更源分别在北京时间 00:25 / 01:25 / 02:25 / 03:25 执行（UTC 分钟换算北京时间不变）。具体 cron 见第二章表格。",
    ),
    ("当前 6 个工作流均无需安装 Playwright", "当前 4 个工作流均无需安装 Playwright"),
]

# 需要从 README 整行删除的 cron 表格行（两源定时信息已不存在）
DROP_CRON_LINES = [
    "| `baidu_internation_news` | `feeds/baidu_internation_news/update.py` | `.github/workflows/baidu_internation_news.yml` | `10 * * * *` | 每小时 10 分 | 1 |",
    "| `baidu_realtime` | `feeds/baidu_realtime/update.py` | `.github/workflows/baidu_realtime.yml` | `40 * * * *` | 每小时 40 分 | 1 |",
]

WF_OLD = "六个源分散"
WF_NEW = "四个源分散"


# ===================== 代码区 =====================
def collect():
    """收集所有待写盘内容，但不落盘；同时完成全部命中校验。"""
    # --- sources.json：正则只切掉目标配置块，保留 CRLF 与其余 7 条 ---
    src_text = SOURCES_JSON.read_bytes().decode("utf-8")
    pattern = r',\r\n    \{\r\n      "name": "baidu_internation_news",.*?\r\n    \}(?=\r\n  \])'
    src_new, hits = re.subn(pattern, "", src_text, count=1, flags=re.S)
    assert hits == 1, "sources.json 配置块未唯一命中"
    names = [x["name"] for x in json.loads(src_new)["sources"]]
    assert "baidu_internation_news" not in names, names
    assert len(names) == 7, names

    # --- README：检测换行符，构造完整规则集 ---
    readme_bytes = README.read_bytes()
    nl = "\r\n" if b"\r\n" in readme_bytes else "\n"
    readme_text = readme_bytes.decode("utf-8")
    rules = list(README_RULES)
    rules.extend((line + nl, "") for line in DROP_CRON_LINES)

    # --- 保留工作流：注释里的源数量 ---
    wf_plan = []
    for name in LEFT_WORKFLOWS:
        path = ROOT / ".github" / "workflows" / (name + ".yml")
        text = path.read_bytes().decode("utf-8")
        wf_plan.append((path, text))

    # --- 校验轮：每条规则必须在对应文件里命中且仅命中 1 次 ---
    for old, _ in rules:
        cnt = readme_text.count(old)
        assert cnt == 1, f"README 规则命中 {cnt} 次：{old[:50]}"
    for path, text in wf_plan:
        cnt = text.count(WF_OLD)
        assert cnt == 1, f"{path.name} 命中 {cnt} 次 {WF_OLD}"

    # --- 生成最终内容（仍在内存中） ---
    for old, new in rules:
        readme_text = readme_text.replace(old, new, 1)
    wf_new = [(p, t.replace(WF_OLD, WF_NEW, 1)) for p, t in wf_plan]
    return src_new, readme_text, wf_new


def commit(src_new, readme_text, wf_new):
    """出口：全部校验通过后统一写盘，保持各文件原有换行符与编码。"""
    SOURCES_JSON.write_bytes(src_new.encode("utf-8"))
    README.write_bytes(readme_text.encode("utf-8"))
    for path, text in wf_new:
        path.write_bytes(text.encode("utf-8"))
    print("OK: sources.json 去掉 1 条配置；README 改 %d 处；4 个工作流注释各改 1 处"
          % (len(README_RULES) + len(DROP_CRON_LINES)))


# ===================== 入口 =====================
if __name__ == "__main__":
    src_new, readme_text, wf_new = collect()
    commit(src_new, readme_text, wf_new)
