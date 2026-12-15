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
FEED_DESC = ("财联社首页「今日风口」三个题材：驱动事件 + 8 个豆包分析入口（概况 / 5W1H / 时间轴 / "
             "信源 / 相关方声音 / 评论 / 影响 / 推演）+ 领涨股与个股投资分析入口。"
             "每个 A股交易日 09:10 与 14:10 定时更新（北京时间）。")
TTL_MINUTES = 60

# 每条条目的标题模板（{name} 为题材名）
ITEM_TITLE_TMPL = "【今日风口】{name}"

# 每条条目的链接模板（{sid} 为题材 ID；接口里的 schema 是 cailianshe:// 深链，不可用）
ITEM_LINK_TMPL = "https://www.cls.cn/subject/{sid}"

# 每条条目的内容卡片（build_rss 用 str.format 填充，占位符只用下面声明的键）
# ⚠ 卡片内不要再写一遍题材名：阅读器把 <title> 渲染成标题，描述里同名文字会显示成重复两行
#   （github_releases 曾因描述首行重复标题被用户两次报「两条重复」）。名称统一交给 <title>。
# 结构照用户 2026-12-10 给定：驱动事件 → 8 个豆包分析入口 → 领涨股 + 投资分析。
# ⚠ 豆包 href 不在模板里拼：模板若含 action JSON 的字面 {} 就得写成 {{}}（content_templates.md 的坑）。
#   改为由 update.py 生成好 href 作为字段传入，模板只剩 {href_xxx}，无需任何转义。
ITEM_CONTENT_TMPL = (
    '<div style="font-family:-apple-system,Segoe UI,sans-serif;line-height:1.9;font-size:14px">'
    '<div>驱动事件：{driver}</div>'
    '<div style="margin:6px 0 0">'
    '<a href="{href_overview}" target="_blank" style="margin-right:14px">概况</a>'
    '<a href="{href_5w1h}" target="_blank" style="margin-right:14px">5W1H</a>'
    '<a href="{href_timeline}" target="_blank" style="margin-right:14px">时间轴</a>'
    '<a href="{href_source}" target="_blank" style="margin-right:14px">信源</a>'
    '<a href="{href_voice}" target="_blank" style="margin-right:14px">相关方声音</a>'
    '<a href="{href_comment}" target="_blank" style="margin-right:14px">评论</a>'
    '<a href="{href_impact}" target="_blank" style="margin-right:14px">影响</a>'
    '<a href="{href_deduce}" target="_blank">推演</a>'
    '</div>'
    '<div style="margin-top:8px">领涨股：'
    '<a href="{href_stock}" target="_blank">{stock_name}</a>'
    '　<a href="{href_analysis}" target="_blank">投资分析</a></div>'
    '</div>'
)

# 豆包 url-action：结构字符照用户模板原样（引号写成 %22），只有 text 的值需要 percent 编码。
# ⚠ 用前后缀拼接而不是 % 格式化：模板里的 %22 会被 % 格式化当成格式符（ValueError: 'p'）。
DOUBAO_URL_PREFIX = ('https://www.doubao.com/chat/url-action?action='
                     '{%22pluginId%22:%22Send_Message%22,%22payload%22:{%22text%22:%22')
DOUBAO_URL_SUFFIX = '%22}}'

# 领涨股行情页（{code} 为接口里的 StockID，如 sz002371）
STOCK_URL_TPL = "https://www.cls.cn/stock?code=%s"

# 8 个豆包分析入口 + 投资分析的指令文案（(href 后缀, 指令模板)，顺序即卡片里的展示顺序）
# 指令里的 {driver} / {name} 为占位符，填充后整段送进豆包
DOUBAO_PROMPTS = [
    ("overview", "{driver}"),
    ("5w1h", "驱动事件“{driver}”的六要素（Who 何人：事件主体，谁；What 何事：发生了什么事；"
             "When 何时：发生时间；Where 何地：发生地点；Why 何故：发生原因；"
             "How 如何：经过、过程、怎么样）。"),
    ("timeline", "驱动事件“{driver}”的时间轴。"),
    ("source", "驱动事件“{driver}”的信源溯源，包括公共媒体及自媒体，剔除衍生信源，"
               "最早信源的链接（包括文字链接、图片链接、视频链接）及相关交叉验证链接。"),
    ("voice", "驱动事件“{driver}”的相关方声音（事件参与方、事件利益涉及方、事件组织管理方的发声）。"),
    ("comment", "驱动事件“{driver}”的有关评论（社会舆论、驱动评论、驱动调查、专业解读、专业研究）。"),
    ("impact", "驱动事件“{driver}”的影响（首先分析一般影响，然后重点分析驱动事件对A股市场的影响："
               "消息传导到A股市场的传导逻辑是什么，会影响A股什么板块和或个股，是什么影响）。"),
    ("deduce", "驱动事件“{driver}”的推演，事件可能走向分析。"),
    ("analysis", "A股{name}，分析其公司概况、主营业务、投资价值、投资风险，分析其近期股价趋势分析，"
                 "包括走势性质、量价关系、龙虎榜资金动向，推演未来股价趋势，"
                 "梳理未来对股价走势影响较大的预期差信息，"
                 "严格按照RFC5545官方标准（单行字段规范，无非法断行）制作关键节点事件的ics文件"
                 "（提前三天触发提醒，采取弹窗提醒方式，SUMMARY编辑规则："
                 "主题词：关键节点事件内容概括词，提醒内容含事件内容及其对股价走势的影响 "
                 "关键看点 关注点 验证点 投资操盘应对建议 关键价格区间与对应仓位变化）。"),
]

# 定时频率（写进工作流，此处仅作对照与文档）：A股交易日每天 2 次
#   2026-12-15 降频：原「timezone: Asia/Shanghai + 每小时 8 次」的密集 cron 在 GitHub
#   调度积压时被大量丢弃（5 个交易日仅 2 次 schedule）→ 改回 UTC 写法、每交易日 2 个触发点，
#   与其它 6 个稳定日更源一致。UTC 01:10 / 06:10 = 北京时间 09:10（开盘前）/ 14:10（下午盘）。
#   周一至周五由 cron 过滤，法定节假日照常触发，但数据无变化时脚本不重写文件、不产生提交。
#   刻意不用 :00 —— 该仓库既有工作流全部避开整点（README：Actions 整点前后排队最严重）。
CRON_EXPRS = ["10 1 * * 1-5", "10 6 * * 1-5"]
CRON_TZ = "UTC"
CRON_LABEL = "A股交易日每日 2 次：北京时间 09:10 / 14:10（UTC 写法，避开整点排队）"

# 停更告警阈值（天）：周五收盘后到周一开盘约 2.7 天，取 3；春节等长假会出现预期内告警
STALE_DAYS = 3

PLATFORM_NOTES = [
    "这条源不经过任何第三方平台：脚本自己取 buildId、自己请求接口、自己拼 RSS，"
    "所以「接口地址过期」这件事对它不存在——每次运行都是现取现拼。",
    "接口不可用时自动降级到首页 HTML：同一个解析函数先剥 __NEXT_DATA__ 再取条款，"
    "所以降级不需要改任何配置，也不需要人工判断。",
    "提取 0 条时不覆盖已发布的 XML（保留上一份），订阅不中断；停更由工作流的新鲜度检查显式报警。",
]
