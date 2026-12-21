# -*- coding: utf-8 -*-
"""
代码块名称: cron-job.org 外部定时器一键创建脚本（cls_fengkou 源）
主要功能: 用 cron-job.org REST API 创建一个 job，每交易日北京时间 15:00
          POST 一次 GitHub workflow_dispatch，绕开 GitHub Actions 不可靠的
          原生 schedule。GitHub token 从本机 git 凭证自动读取，用户只需提供
          cron-job.org API Key；token 绝不写死在文件里。幂等：同名 job 已存在则跳过。

代码块入口: 见同目录 setup_cron_job.bat（设置 CRONJOB_API_KEY 后调用本脚本）
参数配置区: 下方常量（URL / workflow id / schedule / 请求头模板）
代码块出口: 打印创建结果；退出码 0=成功或已存在，1=失败

环境变量（必填，勿提交）:
  CRONJOB_API_KEY   cron-job.org Console > Settings 生成的 API Key
GitHub token: 自动从本机 git credential (github.com) 读取，无需手动提供
"""

# ============ 参数配置区 ============

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

CJ_API = "https://api.cron-job.org"

OWNER = "ghaner"
REPO = "WebFeedGitHubGenerater"
WORKFLOW_ID = "448290489"
REF = "main"
JOB_TITLE = "cls_fengkou dispatch (CST 15:00 trading days)"
GH_API_VERSION = "2022-11-28"

# dispatch 接口：POST，body={"ref":"main"}；headers 在 main() 里拼（含 token）
DISPATCH_URL = ("https://api.github.com/repos/%s/%s/actions/workflows/%s/dispatches"
                % (OWNER, REPO, WORKFLOW_ID))
BODY = json.dumps({"ref": REF}, separators=(",", ":"))

# 北京时间每交易日 15:00 一次（对齐当前原生 cron 0 7 * * 1-5）
# wdays 用 cron-job.org 编码 0=Sunday..6=Saturday → 周一至周五 = [1,2,3,4,5]
SCHEDULE = {
    "timezone": "Asia/Shanghai",
    "minutes": [0],
    "hours": [15],
    "mdays": [-1],
    "months": [-1],
    "wdays": [1, 2, 3, 4, 5],
}


# ============ 入口 ============

def main():
    cj_key = os.environ.get("CRONJOB_API_KEY", "").strip()
    if not cj_key:
        print("缺少环境变量：CRONJOB_API_KEY")
        print("（cron-job.org Console > Settings > API key；在 .bat 里输入，切勿写进脚本）")
        return 1

    gh_pat = read_github_token()
    if not gh_pat:
        print("无法从本机 git 凭证读取 github.com token；请确认本机已用 git 登录过 GitHub")
        return 1

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + gh_pat,
        "X-GitHub-Api-Version": GH_API_VERSION,
        "Content-Type": "application/json",
    }
    job = {
        "enabled": True,
        "title": JOB_TITLE,
        "saveResponses": True,
        "requestMethod": 1,          # 1 = POST
        "url": DISPATCH_URL,
        "extendedData": {"headers": headers, "body": BODY},
        "schedule": SCHEDULE,
    }

    print("=== cron-job.org 外部定时器创建 ===")
    print("  目标接口 : %s" % DISPATCH_URL)
    print("  body     : %s" % BODY)
    print("  频率     : 北京时间周一至周五 15:00 一次（每交易日收盘后）")
    print("  时区     : %s" % SCHEDULE["timezone"])
    print("  GitHub token: 已从本机 git 凭证读取（长度 %d，不回显）" % len(gh_pat))

    existing = api_get_jobs(cj_key)
    if existing is None:
        return 1
    hit = [j for j in existing if j.get("title") == JOB_TITLE]
    if hit:
        jid = hit[0]["jobId"]
        print("  跳过创建：同名 job 已存在（jobId=%s）" % jid)
        print("  如需改配置，在 Console 手动编辑该 job，或先删除再运行本脚本")
        show_job(cj_key, jid)
        return 0

    jid = api_create_job(cj_key, job)
    if not jid:
        return 1
    print("  ✅ 已创建 jobId=%s" % jid)
    show_job(cj_key, jid)
    print("  下一步：在 cron-job.org Console 点该 job 的「Run now」测试，")
    print("          然后到 GitHub Actions 确认出现 workflow_dispatch 运行记录。")
    return 0


# ============ 代码区 ============

def read_github_token():
    """从本机 git credential 读取 github.com 的 token；失败返回空串。token 不落盘、不回显。"""
    try:
        p = subprocess.run(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n",
            capture_output=True, text=True, timeout=15,
        )
    except Exception as e:
        print("  ⚠️  读取本机 git 凭证失败: %s" % e)
        return ""
    for line in p.stdout.splitlines():
        if line.startswith("password="):
            return line[len("password="):].strip()
    return ""


def cj_request(cj_key, method, path, payload=None):
    """调用 cron-job.org API；返回解析后的 dict，失败返回 None"""
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(CJ_API + path, data=data, method=method, headers={
        "Authorization": "Bearer " + cj_key,
        "Content-Type": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        print("  ⚠️  HTTP %s: %s" % (e.code, e.read().decode("utf-8", "replace")[:300]))
        return None
    except Exception as e:
        print("  ⚠️  请求失败: %s" % e)
        return None


def api_get_jobs(cj_key):
    r = cj_request(cj_key, "GET", "/jobs")
    if r is None:
        return None
    return r.get("jobs", [])


def api_create_job(cj_key, job):
    r = cj_request(cj_key, "PUT", "/jobs", {"job": job})
    if not r:
        return None
    jid = r.get("jobId")
    if not jid:
        print("  ⚠️  响应里没有 jobId: %s" % r)
        return None
    return jid


def show_job(cj_key, jid):
    """打印 job 的下次执行时间（若 API 返回预测）"""
    r = cj_request(cj_key, "GET", "/jobs/%s" % jid)
    if not r:
        return
    j = r.get("jobDetails", {})
    nxt = j.get("nextExecution")
    if nxt:
        import datetime
        dt = datetime.datetime.fromtimestamp(nxt, datetime.timezone.utc)
        bj = dt.astimezone(datetime.timezone(datetime.timedelta(hours=8)))
        print("  下次执行（API 预测）: %s（北京时间）" % bj.strftime("%Y-%m-%d %H:%M:%S"))
    print("  状态: %s | 请求方法: %s(1=POST)" % (j.get("enabled"), j.get("requestMethod")))


# ============ 出口 ============

if __name__ == "__main__":
    sys.exit(main())
