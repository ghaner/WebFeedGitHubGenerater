# -*- coding: utf-8 -*-
"""
CCTV 栏目模板验证脚本
==========================================
用途：验证 skill 新增的 assets/per_source_update_cctv.py 与 per_source_workflow_cctv.yml
      实例化后等价于两个已上线源；并用真实 CCTV 官方接口跑通一次生成 RSS。
用法：python test/verify_cctv_template.py
输出：控制台逐项 [OK]/[FAIL]；退出码 0=全通过、1=有失败。
说明：只读 skill 模板与项目既有文件；临时目录由 TemporaryDirectory 自动清理，不写项目源码。
"""

# ===================== 依赖 =====================
import ast
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

# ===================== 参数配置区 =====================
SKILL_DIR = r"C:\Users\ICEBuddha\.workbuddy\skills\WebFeedGitHubGenerater"
REPO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

TPL_PY = os.path.join(SKILL_DIR, "assets", "per_source_update_cctv.py")
TPL_YML = os.path.join(SKILL_DIR, "assets", "per_source_workflow_cctv.yml")
ENGINE_SRC = os.path.join(REPO_DIR, "src", "generate_feed.py")

# 占位符取值全部来自两个已上线源的真实文件（2026-11-29 实测）
CASES = [
    {
        "name": "cctv_bjjt",
        "column": "百家讲坛",
        "values": {
            "{{FEED_NAME}}": "cctv_bjjt",
            "{{TOPIC_ID}}": "TOPC1451557052519584",
            "{{COLUMN_TITLE}}": "百家讲坛",
            "{{COLUMN_SLUG}}": "bjjt",
            "{{FREQ_COMMENT}}": "每天北京时间 04:25（workflow: cctv_bjjt.yml）",
            "{{UTC_CRON}}": "25 20 * * *",
            "{{FREQ_LABEL}}": "每天 04:25（北京时间）",
            "{{STALE_DAYS}}": "3",
        },
        "real_py": os.path.join(REPO_DIR, "feeds", "cctv_bjjt", "update.py"),
        "real_yml": os.path.join(REPO_DIR, ".github", "workflows", "cctv_bjjt.yml"),
        "run_real": True,
    },
    {
        "name": "cctv_jkzl",
        "column": "健康之路",
        "values": {
            "{{FEED_NAME}}": "cctv_jkzl",
            "{{TOPIC_ID}}": "TOPC1451557646802924",
            "{{COLUMN_TITLE}}": "健康之路",
            "{{COLUMN_SLUG}}": "jkzl",
            "{{FREQ_COMMENT}}": "每天北京时间 03:25（workflow: cctv_jkzl.yml）",
            "{{UTC_CRON}}": "25 19 * * *",
            "{{FREQ_LABEL}}": "每天 03:25（北京时间）",
            "{{STALE_DAYS}}": "3",
        },
        "real_py": os.path.join(REPO_DIR, "feeds", "cctv_jkzl", "update.py"),
        "real_yml": os.path.join(REPO_DIR, ".github", "workflows", "cctv_jkzl.yml"),
        "run_real": False,
    },
]

# ===================== 入口 =====================
def main():
    """逐案例验证；返回退出码。"""
    results = []
    for case in CASES:
        print("\n=== 案例：%s（%s）===" % (case["name"], case["column"]))
        inst_py = instantiate(TPL_PY, case["values"])
        inst_yml = instantiate(TPL_YML, case["values"])
        real_py = io.open(case["real_py"], encoding="utf-8", newline="").read()
        real_yml = io.open(case["real_yml"], encoding="utf-8", newline="").read()

        results += check_fulltext(case, inst_py, real_py)
        results += check_config(case, inst_py, real_py)
        results += check_workflow(case, inst_yml, real_yml)
        if case["run_real"]:
            results += run_real_data(case, inst_py)

    print("\n=== 汇总 ===")
    for label, ok in results:
        print("  [%s] %s" % ("OK" if ok else "FAIL", label))
    failed = [r for r in results if not r[1]]
    print("  共 %d 项检查，通过 %d，失败 %d" % (len(results), len(results) - len(failed), len(failed)))
    return 1 if failed else 0

# ===================== 代码区 =====================

def norm(text):
    """统一换行符，消除 CRLF/LF 差异（jkzl 真实文件为 CRLF）。"""
    return text.replace("\r\n", "\n")


def instantiate(path, values):
    """读模板并替换 {{占位符}}：两个模板各含不同子集，按文件实际出现的占位符校验覆盖。"""
    text = io.open(path, encoding="utf-8", newline="").read()
    found = set(re.findall(r"\{\{[A-Z_]+\}\}", text))
    unknown = found - set(values)
    if unknown:
        raise ValueError("模板 %s 含未定义占位符：%s" % (os.path.basename(path), sorted(unknown)))
    for key, val in values.items():
        text = text.replace(key, val)
    if "{{" in text:
        raise ValueError("模板 %s 存在未替换占位符" % os.path.basename(path))
    return text


def cfg_of(text):
    """用 ast 从脚本文本取出 CONFIG 字典，不执行脚本、不 import 引擎。"""
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "CONFIG" for t in node.targets
        ):
            return ast.literal_eval(node.value)
    raise ValueError("脚本中未找到 CONFIG")


def yml_keys(text):
    """抽取工作流的关键配置项（模板第 4 行的仓库数量注释有意通用化，不参与全文比对）。"""
    text = norm(text)  # cctv_jkzl.yml 是 CRLF，统一后 $ 才能正确匹配行尾
    def grab(pat):
        m = re.search(pat, text, re.M)
        return m.group(1).strip() if m else None
    return {
        "name": grab(r"^name:\s*(.+)$"),
        "cron": grab(r'cron:\s*"([^"]+)"'),
        "FEED_NAME": grab(r"^  FEED_NAME:\s*(\S+)$"),
        "STALE_DAYS": grab(r"^  STALE_DAYS:\s*(\d+)$"),
    }


def check_fulltext(case, inst_py, real_py):
    """实例化脚本与已上线脚本全文等价（归一化换行后）。"""
    ok = norm(inst_py) == norm(real_py)
    return [("脚本模板实例化后与 %s/update.py 全文一致" % case["name"], ok)]


def check_config(case, inst_py, real_py):
    """CONFIG 字典完全相等；并单独核对 5 个站点专属值。"""
    a, b = cfg_of(inst_py), cfg_of(real_py)
    v = case["values"]
    checks = [("CONFIG 字典与已上线脚本完全相等", a == b),
              ("CONFIG.name = %s" % v["{{FEED_NAME}}"], a.get("name") == v["{{FEED_NAME}}"]),
              ("CONFIG.url 含正确 topicID", v["{{TOPIC_ID}}"] in a.get("url", "")),
              ("CONFIG.feed_title 含栏目名", "《%s》" % v["{{COLUMN_TITLE}}"] in a.get("feed_title", "")),
              ("CONFIG.feed_link 指向正确栏目页", a.get("feed_link", "").endswith("/lm/%s/index.shtml" % v["{{COLUMN_SLUG}}"])),
              ("CONFIG.tz 为 +0800", a.get("tz") == "+0800")]
    return checks


def check_workflow(case, inst_yml, real_yml):
    """工作流模板实例化后的关键配置与已上线工作流一致。"""
    a, b = yml_keys(inst_yml), yml_keys(real_yml)
    return [("工作流模板实例化后 4 个关键配置项与 %s.yml 一致" % case["name"], a == b),
            ("cron = %s" % case["values"]["{{UTC_CRON}}"], a["cron"] == case["values"]["{{UTC_CRON}}"]),
            ("STALE_DAYS = %s" % case["values"]["{{STALE_DAYS}}"], a["STALE_DAYS"] == case["values"]["{{STALE_DAYS}}"])]


def run_real_data(case, inst_py):
    """在临时目录实跑实例化脚本（真实 CCTV 接口），校验生成的 RSS。"""
    checks = []
    with tempfile.TemporaryDirectory(prefix="cctv_tpl_") as td:
        feed_dir = os.path.join(td, "feeds", case["name"])
        src_dir = os.path.join(td, "src")
        os.makedirs(feed_dir)
        os.makedirs(src_dir)
        script = os.path.join(feed_dir, "update.py")
        io.open(script, "w", encoding="utf-8", newline="\n").write(inst_py)
        shutil.copyfile(ENGINE_SRC, os.path.join(src_dir, "generate_feed.py"))

        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.run([sys.executable, script], cwd=td, env=env,
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=120)
        checks.append(("实例化脚本实跑成功（exit 0）", proc.returncode == 0))
        if proc.returncode != 0:
            print(proc.stdout[-800:])
            print(proc.stderr[-800:])
            return checks

        xml_path = os.path.join(td, case["name"] + ".xml")
        checks.append(("生成 %s.xml" % case["name"], os.path.isfile(xml_path)))
        if not os.path.isfile(xml_path):
            return checks
        print("  --- 子进程输出（末 3 行）---")
        for line in proc.stdout.strip().splitlines()[-3:]:
            print("  " + line)

        ch = ET.parse(xml_path).getroot().find("channel")
        items = ch.findall("item")
        checks.append(("XML 良构且 item 数 = 50", len(items) == 50))
        checks.append(("channel.title 正确", ch.findtext("title") == "CCTV《%s》最新节目" % case["column"]))

        bad = 0
        for it in items:
            t = it.findtext("title") or ""
            l = it.findtext("link") or ""
            d = it.findtext("description") or ""
            p = it.findtext("pubDate") or ""
            if not t or not l.startswith("http") or not d or not p.endswith("+0800"):
                bad += 1
        checks.append(("结构异常条目 = 0（标题/绝对 link/CDATA/pubDate）", bad == 0))

        no_poster = sum(1 for it in items
                        if not re.search(r'<img src="https?://', it.findtext("description") or ""))
        checks.append(("缺绝对海报的条目 = 0", no_poster == 0))
        checks.append(("首条 pubDate 带 +0800", (items[0].findtext("pubDate") or "").endswith("+0800")))

        live_path = os.path.join(REPO_DIR, case["name"] + ".xml")
        live = ET.parse(live_path).getroot().find("channel").findall("item")
        checks.append(("与仓库现有 %s.xml 条目数一致" % case["name"], len(items) == len(live)))
        checks.append(("与仓库现有 %s.xml 首条标题/日期一致" % case["name"],
                       items[0].findtext("title") == live[0].findtext("title")
                       and items[0].findtext("pubDate") == live[0].findtext("pubDate")))
        print("  首条：%s | %s" % (items[0].findtext("title"), items[0].findtext("pubDate")))
    return checks

# ===================== 出口 =====================
if __name__ == "__main__":
    sys.exit(main())
