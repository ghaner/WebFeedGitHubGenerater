# -*- coding: utf-8 -*-
"""
代码块名称: 财联社「今日风口」GitHub Pages 订阅源 · 单一数据源配置
主要功能: 集中存放该源的全部可配置参数（探针页、接口模板、真值路径、订阅属性、内容模板、
          定时频率说明），供单源脚本 feeds/cls_fengkou/update.py、离线校验与报告共用。
          平台侧不用手填任何东西，因此这里没有「规则串」，只有脚本要用的参数。

代码块入口: import feed_config
参数配置区: 见下方常量
代码块出口: 无副作用，仅提供常量
"""

# ============ 参数配置区（用户可改） ============

# 源标识：决定 feeds/cls_fengkou/、.github/workflows/cls_fengkou.yml 与 cls_fengkou.xml 的名字
FEED_NAME = "cls_fengkou"

# GitHub 账号与目标仓库（本源部署在已有的多源仓库里，订阅地址由这两项拼出）
GITHUB_USER = "ghaner"
REPO_NAME_HINT = "WebFeedGitHubGenerater"
FEED_URL_TPL_HINT = "https://%s.github.io/%%s/%s.xml" % (GITHUB_USER, FEED_NAME)

# 降级源兼「订阅链接」：首页。地址永久不变，但页面里数据在 43%~45% 处
PAGE_URL = "https://www.cls.cn/"

# buildId 探针页：10 KB，buildId 位置靠前。⚠ 该页没有「今日风口」数据，只能用来取 buildId
BUILD_ID_PROBE = "https://www.cls.cn/hotplate"

# 接口模板：每次运行现拼，绝不把某个 buildId 写死在 xml 或工作流里
API_URL_TPL = "https://www.cls.cn/_next/data/%s/index.json"

# 文档示例值（仅用于说明「上一次抓到的是什么」，脚本不会读它）
API_BUILD_ID_SAMPLE = "r8KC9oJYi4irUZIlxxeWE"

# 数据在响应里的路径（接口 JSON 与首页 __NEXT_DATA__ 的 props 下同构）
TRUTH_PATH = ["pageProps", "recommendSubjectData", "today_tuyeres"]

# 订阅属性
FEED_TITLE = "财联社 · 今日风口"
FEED_LINK = PAGE_URL
FEED_DESC = ("财联社首页「今日风口」三个题材：题材名 + 驱动逻辑 + 关注度。"
             "每个 A股交易日 9:10-16:10 每小时自动更新（北京时间）。")
TTL_MINUTES = 60

# 每条条目的标题模板（{name} 为题材名）
ITEM_TITLE_TMPL = "【今日风口】{name}"

# 每条条目的链接模板（{sid} 为题材 ID；接口里的 schema 是 cailianshe:// 深链，不可用）
ITEM_LINK_TMPL = "https://www.cls.cn/subject/{sid}"

# 每条条目的内容卡片（build_rss 用 str.format 填充，占位符只用下面声明的键）
# ⚠ 卡片内不要再写一遍题材名：阅读器把 <title> 渲染成标题，描述里同名文字会显示成重复两行
#   （github_releases 曾因描述首行重复标题被用户两次报「两条重复」）。名称统一交给 <title>。
ITEM_CONTENT_TMPL = (
    '<div style="font-family:-apple-system,Segoe UI,sans-serif;line-height:1.75;font-size:14px">'
    '<p style="margin:0"><b>驱动 |</b> {driver}</p>'
    '<p style="margin:8px 0 0;color:#888;font-size:13px">关注度：{attn} ｜ 题材 ID：{sid}</p>'
    '<p style="margin:6px 0 0;font-size:13px"><a href="{link}">打开题材页 ›</a></p>'
    '</div>'
)

# 定时频率（写进工作流，此处仅作对照与文档）：A股交易日 9-16 点每小时
#   北京时间 09:10-16:10 = UTC 01:10-08:10；周一至周五由 cron 过滤，法定节假日照常触发
#   但数据无变化时脚本不重写文件、工作流不产生提交，因此不会污染仓库历史。
#   刻意不用 :00 —— 该仓库既有的 7 个工作流全部避开整点（README：Actions 整点前后排队最严重）。
CRON_UTC = "10 1-8 * * 1-5"
CRON_LABEL = "A股交易日 9:10-16:10 每小时（UTC 01:10-08:10，避开整点排队）"

# 停更告警阈值（天）：周五收盘后到周一开盘约 2.7 天，取 3；春节等长假会出现预期内告警
STALE_DAYS = 3

PLATFORM_NOTES = [
    "这条源不经过任何第三方平台：脚本自己取 buildId、自己请求接口、自己拼 RSS，"
    "所以「接口地址过期」这件事对它不存在——每次运行都是现取现拼。",
    "接口不可用时自动降级到首页 HTML：同一个解析函数先剥 __NEXT_DATA__ 再取条款，"
    "所以降级不需要改任何配置，也不需要人工判断。",
    "提取 0 条时不覆盖已发布的 XML（保留上一份），订阅不中断；停更由工作流的新鲜度检查显式报警。",
]
