# 通用「网址 → RSS」生成仓库（WebFeedGitHubGenerater）

把任意「按更新排序的列表页」做成可被 **URL 订阅**的 RSS（供 Distill Web Monitor、Feedly、Fluent Reader 等只接受 URL 的阅读器使用）。
**一个仓库支持多个网址，每个网址生成一个独立的 `<name>.xml`**。2026-11-29 起改为**一源一脚本**：每个源有自己的 `feeds/<name>/update.py` 和 `.github/workflows/<name>.yml`，频率逐源设定；`sources.json` 与全量脚本仅作旧模式兼容。

> 背景：seedog.cc、kkys14.com 这类站点都没有原生 RSS。本仓库用 GitHub Actions 在仓库内定时抓取并生成 RSS，再由 GitHub Pages 提供公网 URL；本机脚本仅作备用刷新。

---

## 一、仓库结构
```
WebFeedGitHubGenerater/
├── .github/workflows/<name>.yml     # ★ 每个源一个定时任务（cron / 停更阈值逐源设定）
├── feeds/<name>/update.py           # ★ 每个源一个更新脚本：只含该源 CONFIG，调用共享引擎
├── src/
│   ├── generate_feed.py             # 共享引擎（抓取/解析/RSS 构建，零依赖）
│   └── sources.json                 # 旧全量模式配置快照，不再作为新增/修改源的入口
├── *.xml                           # 生成的 RSS（每源一个 <name>.xml，已由 Pages 托管）
├── test/                           # 调试与探测脚本（推导抓取手段用，不参与正式生成）
├── publish.bat                     # 本机逐个运行更新脚本 + git 提交 + 推送（备用刷新）
├── .gitignore
└── README.md
```

## 二、当前已配置的源（一源一脚本）
| name | 订阅地址 | 网址 | parser | 状态 |
|---|---|---|---|---|
| `seedog` | — | https://seedog.cc/?order=update | `seedog`（专用）+ `fetch:browser` | 已移除（2026-11-29 用户删除脚本、工作流与 XML，不再恢复） |
| `yszzq` | https://ghaner.github.io/WebFeedGitHubGenerater/yszzq.xml | https://www.yszzq.com/ziyuan/web/19_0_0_0_newstime_0.html | `generic`（已验证） | ✅ 正常，生成 `yszzq.xml`（24 条，资源站官网列表） |
| `yszzq_api` | https://ghaner.github.io/WebFeedGitHubGenerater/yszzq_api.xml | https://www.yszzq.com/ziyuan/api/20_0_0_0_newstime_0.html | `generic`（已验证） | ✅ 正常，生成 `yszzq_api.xml`（**10 条/页，已过滤「失效」接口**，标题旁以灰色小标签标「赞助」） |
| `yszzq_jiexi` | https://ghaner.github.io/WebFeedGitHubGenerater/yszzq_jiexi.xml | https://www.yszzq.com/ziyuan/jiexi/21_0_0_newstime_0.html | `generic`（已验证） | ✅ 正常，生成 `yszzq_jiexi.xml`（**11 条/页，已过滤「失效」接口**，含解析地址 / 收费 / 格式，标题旁标「赞助」） |
| `cctv_jkzl` | https://ghaner.github.io/WebFeedGitHubGenerater/cctv_jkzl.xml | https://tv.cctv.com/lm/jkzl/index.shtml（接口：`api.cntv.cn/NewVideo/getVideoListByColumn`） | `json`（已验证） | ✅ 正常，生成 `cctv_jkzl.xml`（**50 条**，含播出时间 `pubDate`、时长、节目简介、竖版海报） |
| `cctv_bjjt` | https://ghaner.github.io/WebFeedGitHubGenerater/cctv_bjjt.xml | https://tv.cctv.com/lm/bjjt/index.shtml（接口：`api.cntv.cn/NewVideo/getVideoListByColumn`） | `json`（已验证） | ✅ 正常，生成 `cctv_bjjt.xml`（**50 条**，复用《健康之路》模板：播出时间 `pubDate`、时长、节目简介、竖版海报） |
| `cctv_jkzg` | https://ghaner.github.io/WebFeedGitHubGenerater/cctv_jkzg.xml | https://tv.cctv.com/lm/jkzg/index.shtml（接口：`api.cntv.cn/NewVideo/getVideoListByColumn`） | `json`（已验证） | ✅ 正常，生成 `cctv_jkzg.xml`（**50 条**，每周一更新；同模板。★ 注意 `jkzg` = 《健康中国》，与 `jkzl` = 《健康之路》仅差一个字母，勿混） |
| `github_releases` | https://ghaner.github.io/WebFeedGitHubGenerater/github_releases.xml | GitHub REST API：`api.github.com/repos/<owner>/<repo>/releases`（14 个仓库） | 专用聚合解析器（已验证） | ✅ 正常，生成 `github_releases.xml`（**134 条**，14 个仓库共用 1 个脚本 / 1 个工作流 / 1 个 XML；特例，不扩展到其他网页源） |
| `cls_fengkou` | https://ghaner.github.io/WebFeedGitHubGenerater/cls_fengkou.xml | https://www.cls.cn/hotplate（数据接口：`www.cls.cn/_next/data/<buildId>/index.json`） | 专用（`recommendSubjectData.today_tuyeres`，已验证） | ✅ 正常，生成 `cls_fengkou.xml`（**3 条**，财联社「今日风口」：驱动事件 + 8 个豆包分析入口（概况/5W1H/时间轴/信源/相关方声音/评论/影响/推演）+ 领涨股与个股投资分析入口；A股交易日 9-16 点每小时刷新） |
| `kkys14` | — | https://www.kkys14.com/label/new.html | `generic` + cookie 直连 | 已移除（2026-11-29 用户删除脚本、工作流与 XML，不再恢复） |
| `xuangutong` | — | https://xuangutong.com.cn/jingxuan（接口：`baoer-api.xuangubao.com.cn/api/v6/message/featured`） | `xuangutong`（专用） | 已移除（2026-11-29 用户删除脚本、工作流与 XML，不再恢复） |
| `baidu_internation_news` | — | https://top.baidu.com/board?tab=internation_news（接口：`top.baidu.com/api/board?tab=internation_news`） | `json` | 已移除（2026-11-29 用户删除脚本、工作流与 XML，不再恢复） |
| `baidu_realtime` | — | https://top.baidu.com/board?tab=realtime（接口：`top.baidu.com/api/board?tab=realtime`） | `json` | 已移除（2026-11-29 用户删除脚本、工作流与 XML，不再恢复） |

> 订阅地址统一形如 `https://ghaner.github.io/WebFeedGitHubGenerater/<name>.xml`，可直接复制进阅读器；已移除的源填 `—`（其 XML 已删除，订阅会 404）。

每个源对应一个脚本和一个工作流，互不影响；改某个源的频率只改它自己的 workflow（GitHub Releases 聚合特例见 §4.2）：

| 源 | 更新脚本 | 定时工作流 | UTC cron | 北京时间 | STALE_DAYS |
|---|---|---|---|---|---|
| `yszzq` | `feeds/yszzq/update.py` | `.github/workflows/yszzq.yml` | `25 16 * * *` | 每天 00:25 | 3 |
| `yszzq_api` | `feeds/yszzq_api/update.py` | `.github/workflows/yszzq_api.yml` | `25 17 * * *` | 每天 01:25 | 3 |
| `yszzq_jiexi` | `feeds/yszzq_jiexi/update.py` | `.github/workflows/yszzq_jiexi.yml` | `25 18 * * *` | 每天 02:25 | 3 |
| `cctv_jkzl` | `feeds/cctv_jkzl/update.py` | `.github/workflows/cctv_jkzl.yml` | `25 19 * * *` | 每天 03:25 | 3 |
| `cctv_bjjt` | `feeds/cctv_bjjt/update.py` | `.github/workflows/cctv_bjjt.yml` | `25 20 * * *` | 每天 04:25 | 3 |
| `cctv_jkzg` | `feeds/cctv_jkzg/update.py` | `.github/workflows/cctv_jkzg.yml` | `25 1 * * 1` | **每周一 09:25** | 10 |
| `github_releases` | `feeds/github_releases/update.py` | `.github/workflows/github_releases.yml` | `25 21 * * *` | 每天 05:25 | 3 |
| `cls_fengkou` | `feeds/cls_fengkou/update.py` | `.github/workflows/cls_fengkou.yml` | `10 1 * * 1-5` + `10 6 * * 1-5`（UTC） | **A股交易日每日 2 次：09:10 / 14:10（北京）** | 3 |

> 触发时刻分散：6 个日更源分别落在 UTC 16/17/18/19/20/21 点的 25 分（北京 00:25 / 01:25 / 02:25 / 03:25 / 04:25 / 05:25，最后一个是 `github_releases`）；另有 1 个周更源 `cctv_jkzg` 落在 UTC 周一 01:25（北京周一 09:25）；`cls_fengkou` 落在 UTC 01:10 与 06:10（北京 09:10 开盘前 / 14:10 下午盘，仅周一到周五）。2026-12-15 由「每小时 8 次 + IANA 时区」降频为此 2 点 UTC 写法：原密集 cron 在 GitHub 调度积压时被大量丢弃（5 个交易日仅 2 次 schedule），改为与其它日更源一致的低频 UTC 写法。除周一 UTC 01 点同时有 `cls_fengkou`（01:10）与 `cctv_jkzg`（01:25）两点外，其余每小时最多 1 个触发点，两两间隔至少 15 分钟，且都避开 :00 整点——GitHub Actions 整点前后排队最严重，官方建议把定时任务安排在该小时的其他时间。yszzq 三源分到三个不同小时、间隔 1 小时，比原先同小时内挤 5～10 分钟更不容易触发站点限速。

> 表中只列仍在运行的 8 个源；`seedog` / `kkys14` / `xuangutong` / `baidu_internation_news` / `baidu_realtime` 的脚本、工作流与 XML 已于 2026-11-29 移除，不再恢复，相关原理见下文的历史存档段落。

> 八个源靠「不同小时 + 不同分钟」分散，避免多个独立工作流同时 `git pull --rebase` + `git push` 到同一个 main 分支；以后新增源仍按此原则另选时刻，不要复用已有分钟。GitHub 官方说明：整点属高负载时段，排队作业可能被丢弃，建议安排在该小时的其他时间。

**内容模板「豆包新闻分析」**：新闻事件卡片的具名模板——封面图上方叠标题、下方摘要，再附 6 个豆包分析入口（概况 / 5W1H / 时间轴 / 信源 / 评论 / 影响）。曾用于 `baidu_internation_news` 与 `baidu_realtime`（两源已于 2026-11-29 移除，当前无活跃源使用本模板）；当时两个源的 `update.py` 都在 `CONFIG` 里以 `template_name` 标注；模板全文、占位符映射与转义注意事项见 skill `WebFeedGitHubGenerater` 的 `references/content_templates.md`。新增新闻/榜单类源可复用，影视/接口类源不适用。

**seedog 怎么通的（2026-11-24 修复；该源已于 2026-11-29 移除，以下仅作历史存档）**：该站没有原生 RSS/API，Cloudflare **按 IP 信誉**挑战——本地与 CI 出口直连均 403「Just a moment...」，公共代理（allorigins/codetabs/corsproxy）出口同样被挑战，所有非浏览器手段都拿不到。真实浏览器（Edge/Chromium）JS **一次即过**（实测 200、20 条 cover、无挑战）。因此 `feeds/seedog/update.py` 的 `CONFIG` 里单独设了 `"fetch": "browser"`（只这一个源开浏览器，其它源不受影响），`seedog.yml` 自带 Playwright 安装与 Xvfb 启动。内容、解析规则、订阅地址 **均未改变**。

**停更告警（2026-11-29 起逐源独立）**：每个 `<name>.yml` 末尾都有「Validate XML, check freshness」步骤，读本源 `*.xml` 的 `lastBuildDate`，超过该源 `STALE_DAYS`（当前日更/盘中源均为 3 天、周更源 `cctv_jkzg` 为 10 天）就输出 `::warning::` 注解——不再让 workflow「全绿」掩盖 feed 停更。阈值直接写在对应 workflow 的 `env.STALE_DAYS`，告警**不阻断**流程、不影响订阅。

**财联社「今日风口」怎么取的（2026-12-10）**：`https://www.cls.cn/hotplate` 是 Next.js 站，页面 HTML 只是 10 KB 外壳，数据在 `_next/data/<buildId>/index.json` 接口的 `pageProps.recommendSubjectData.today_tuyeres` 里（与首页 `__NEXT_DATA__` 同构）。`buildId` 会随发版变化，因此脚本**每次运行现取现拼**、绝不写死；接口不可用时自动降级解析首页 HTML。接口直连 200、连 UA 都不校验，故本源不需要 Playwright。`schema` 字段是 `cailianshe://` 深链（阅读器打不开），链接统一改拼 `https://www.cls.cn/subject/<id>`。收盘后与节假日数据不变，脚本比对内容指纹，无实质变化时不重写文件（`lastBuildDate` 不动），因此节假日触发不会产生空提交。

**kkys14 怎么通的（该源已于 2026-11-29 移除，以下仅作历史存档）**：该站有 cdndefend JS 算力挑战，直连会得到 HTTP 850 挑战页；但**挑战通过的浏览器会发放
`cdndefend_js_cookie`，该值在有效期内可被 `urllib` 复用**，带上它直连即返回 200 与完整的**服务端渲染 HTML**
（实测 1.06 秒 / 24 条，且不校验 UA）。所以这个源**不需要 Playwright、也不需要等 SPA 渲染**。
站点另有反调试跳转（约 3.9 秒后跳到百度），这正是原先"取到 0 条"的真正原因；现在完全绕过 DOM，不受影响。
**注意值会轮换**：2026-11-14 17:00 铸的值可用一小时以上，17:40 铸的新值直连被拒（850）。
cookie 失效时 `cookie_recovery` 会尝试自动刷新并重连，但这是尽力而为；长期 850 需手工换值（见第六章）。

## 三、让你的阅读器拿到 URL（两步）

### 步骤 1：开启 GitHub Pages
1. 仓库 **Settings → Pages**。
2. **Build and deployment → Source** 选 **Deploy from a branch**；**Branch** 选 `main`，目录 **`/ (root)`**，保存。
3. 稍等一两分钟，访问 `https://ghaner.github.io/WebFeedGitHubGenerater/yszzq.xml` 应能见到 RSS XML。
4. 把这个 URL 填进 Distill Web Monitor 的 **Feed → GET** 输入框即可订阅。

> 每个源对应一个文件：`https://ghaner.github.io/WebFeedGitHubGenerater/<name>.xml`（name 见对应 `feeds/<name>/update.py`）。

### 步骤 2：保持更新（★ GitHub Action 自动完成）
无需任何手动操作：每个源自己的工作流按自己的 cron 跑 `feeds/<name>/update.py` → 抓取 → 只提交该源的 `*.xml`。
- 6 个日更源分别在北京时间 00:25 / 01:25 / 02:25 / 03:25 / 04:25 / 05:25 执行（UTC 分钟换算北京时间不变）；周更源 `cctv_jkzg` 在**每周一北京时间 09:25**（UTC `25 1 * * 1`）执行；源 `cls_fengkou` 在 **A股交易日北京时间 09:10 与 14:10 每日 2 次**（UTC `10 1 * * 1-5` + `10 6 * * 1-5`，2026-12-15 由每小时 8 次降频）。具体 cron 见第二章表格。
- 当前 8 个工作流均无需安装 Playwright（原 `seedog` 的 browser + Xvfb 与 `kkys14` 的 cookie 自愈已随源移除，原理见下文存档）。
- 若某次被反爬拦截（命中挑战页或提取 0 条），脚本**不覆盖**该 feed，保留上一次成功结果，订阅不中断；超过本源 `STALE_DAYS` 会在该源 Actions 页告警。
- 改周期只改对应 `.github/workflows/<name>.yml` 的 `cron`（标准 cron，**UTC**）；改本源停更阈值只改同文件的 `env.STALE_DAYS`。
- 手动刷新入口：**Actions → Refresh <name> feed → Run workflow**，一次只刷一个源。

## 四、如何新增一个网址（核心用法）
提示词只需给「**一个信息源 + 更新频率**」。落地时复制单源脚本模板到 `feeds/<name>/update.py`，把下面这段作为它的 `CONFIG`（不要再往 `sources.json` 追加）：
```json
{
  "name": "mysite",                       // 生成的文件名将是 mysite.xml
  "parser": "generic",                    // 规整站点用 generic；复杂站点可加专用 parser
  "url": "https://example.com/?order=new",
  "base": "https://example.com",
  "feed_title": "我的站点 最近更新",
  "feed_desc": "……",
  "ttl": 60,
  "item_block": "<div class=\"vod\">(.*?)</div>",   // 一个捕获组 = 一个条目块
  "fields": {                                       // 各字段正则
    "poster": {"pattern": "<img src=\"([^\"]+)\"", "group": 1, "abs": true},
    "link":   {"pattern": "href=\"([^\"]+)\"", "group": 1, "abs": true},
    "title":  {"pattern": "<h3>(.*?)</h3>", "group": 1, "strip_tags": true},
    "meta":   {"pattern": "<span>(.*?)</span>", "group": 1, "strip_tags": true}
  },
  "template": "<div><a href=\"{link}\"><img src=\"{poster}\"></a><b>{title}</b><p>{meta}</p></div>"
}
```
- 字段 `abs:true` 会把相对链接用 `base` 补成绝对地址；`strip_tags:true` 去掉 HTML 标签。
- `template` 是每条 `<description>` 的 HTML 卡片，`{字段名}` 会替换为提取结果。
- `fetch` 可选值：
  - `"http"`（默认）：`urllib` 直连，最快，适合无 JS 挑战的站点。
  - `"browser"`：Playwright 无头浏览器，能跑 JS 过 cdndefend / Cloudflare 挑战、并等待 SPA 渲染完再取 HTML；
    较慢，需要本机或 CI 先装 `pip install playwright && python -m playwright install chromium`，
    并可配 `wait_selector`（等某元素出现）、`settle`（额外稳定秒数）、`limit`（最多取几条）。
    该源的工作流里把 `Install Playwright` 步骤的 `if` 设为 `${{ true }}`；browser 且有头模式还需启动 Xvfb（照 `seedog.yml`）。
- `limit`：只保留前 N 条（首页常混入推荐位/专题位，用它控制条目数）。
- 源级 `headers`：自定义请求头，如 `{"Cookie": "cdndefend_js_cookie=..."}`。用于「挑战页发放静态 cookie 后即可直连」的站点，不填则不发额外头（行为与原来一致）。
- `cookie_recovery` / `cookie_name` / `cookie_wait`：cookie 自愈开关与参数，见第六章。
- 字段级 `base`：`fields.<名>.base` 可单独指定补全域名，用于「正文在主域、图片在另一台域名」的站（kkys14 的海报就走 `vres.*`）。不填则回落到源级 `base`。
- 再复制 `.github/workflows/<name>.yml`，填好 cron / STALE_DAYS，提交推送后该工作流就开始独立生成 `mysite.xml`。
- 字段 `ua` / `timeout` 已写进每个单源 `CONFIG`（从原 `sources.json` 顶层复制），`parse_xuangutong` 这类需要二次请求的解析器会用到。

### 4.1 站点有 JSON 接口时用 `parser:"json"`（比解析 HTML 稳得多）

很多站点的列表是前端 XHR 拉 JSON 渲染的（CCTV 就是此类），HTML 里没有条目，正则无从下手。
此时直接抓接口，用 `parser:"json"`：

```json
{
  "name": "cctv_jkzl",
  "parser": "json",
  "url": "https://api.cntv.cn/NewVideo/getVideoListByColumn?id=TOPC1451557646802924&n=50&sort=desc&p=1&d=&mode=0&serviceId=tvcctv",
  "base": "https://tv.cctv.com",
  "feed_title": "CCTV《健康之路》最新节目",
  "feed_link": "https://tv.cctv.com/lm/jkzl/index.shtml",
  "tz": "+0800",
  "items_path": "data.list",
  "fields": {
    "link":  {"key": "url", "abs": true},
    "title": {"key": "title", "strip_tags": true},
    "date":  {"key": "time", "date": "%Y-%m-%d %H:%M:%S"}
  },
  "template": "<div><b><a href=\"{link}\">{title}</a></b><p>{date}</p></div>"
}
```

| 配置项 | 含义 |
|---|---|
| `items_path` | 条目数组在 JSON 中的点号路径（如 `data.list`），取到非数组则视为 0 条并跳过该源 |
| `fields.*.key` | 该字段对应的 JSON 键（支持 `data.list.0.title` 这类点号路径） |
| `fields.*.strip_tags` / `abs` | 同 `generic`：去 HTML 标签 / 用 `base` 补全相对链接 |
| `fields.*.date` | 时间格式（`strptime` 语法）。命中后自动生成 `<pubDate>`，阅读器可按发布时间排序 |
| `fields.*.date_ts` | `true` 表示该键是**秒级 Unix 时间戳**（如 `created_at`）。按 `tz` 换算后生成 `<pubDate>`，与运行机器的时区无关 |
| `tz` | 上述时间所在时区，默认 `+0800`（北京时间），直接写入 RSS 的 `pubDate` |
| `feed_link` | `<channel><link>` 指向的人类可读页面（不填则用 `url`，接口型源建议填） |

**CCTV 栏目页怎么找接口与栏目 ID**：打开栏目页 → 查看源码里 `var topicID = 'TOPC…'`
（《健康之路》`jkzl` = `TOPC1451557646802924`；《百家讲坛》`bjjt` = `TOPC1451557052519584`；《健康中国》`jkzg` = `TOPC1718343404927731`）
→ 接口模板 `https://api.cntv.cn/NewVideo/getVideoListByColumn?id=<topicID>&n=50&sort=desc&p=<页码>&d=&mode=0&serviceId=tvcctv`。
换栏目只改 `id`；`n` 控制条数（实测 50 可用），`sort=desc` 让官方列表以最新在前返回（实测偶有专题插队，严格时间排序由阅读器依据 `pubDate` 完成）。该接口普通 `urllib` 直连即可，无需 Referer/浏览器。
本仓库的 `cctv_bjjt` 即按 `cctv_jkzl` 模板复制、只换 `id` / 标题 / `feed_link` 而来，两者共用同一套 `parser:json` 字段与内容卡片；`cctv_jkzg`（《健康中国》，周更）同样按该模板实例化，仅额外把 `ttl` 调成 720 分钟以匹配周更频率。

### 4.2 GitHub Releases 聚合源（特例：一个脚本覆盖多个仓库）
仅当信息源是 **GitHub 仓库的 Releases** 时才使用本特例：14 个仓库共用 `feeds/github_releases/update.py`、`.github/workflows/github_releases.yml` 与 `github_releases.xml`，**不是**普通网页的新增方式，不能据此给其它网站合脚本。
- 仓库列表写在脚本头部 `REPOS = [("owner", "repo"), …]`；每仓取最新 10 条 release（含预发布、跳过 draft），按 GitHub `published_at` 统一换算成北京时间 `pubDate`，再按时间倒序保留 140 条，确保 14 个仓库都有条目。
- 接口：`GET https://api.github.com/repos/<owner>/<repo>/releases?per_page=10`。本地可在被限流时把 token 写进 `src/local_secrets.json` 的 `GITHUB_TOKEN`；云端工作流用自动注入的 `secrets.GITHUB_TOKEN`，无需手动建 Secret。
- 单个仓库 404 / 限流 / 网络失败只跳过该仓库并打 `::warning::`；全部失败则不写盘、保留旧 XML。工作流还检查聚合 XML 是否覆盖预期仓库数，并在 `lastBuildDate` 超过 3 天时告警。
- 增删仓库：改 `REPOS`、脚本里 `feed_title` 的数字、工作流 `env.EXPECTED_REPOS`，再本地跑一次验证；不要改共享引擎或其它源。详细方法论与模板见 skill `WebFeedGitHubGenerater` 的 `references/github_releases_feed.md`。

**xuangutong（选股通）的情况：SSR 页面 + 登录墙，但接口公开**（2026-11-16 实测）：
`/jingxuan` 是 Nuxt SSR，主列表对未登录用户只渲染一句「登录后可查看全部内容」（`guest-login-prompt`），
DOM 里一条数据都没有 —— 所以**不要**在这里找 `item_block`，也不要指望 `fetch:"browser"`。
它由专用的 `parser:"xuangutong"` 处理，串起三个接口：

| 用途 | 接口 | 是否需登录 |
|---|---|---|
| 列表 | `GET https://baoer-api.xuangubao.com.cn/api/v6/message/featured?subj_ids=<栏目ID,逗号分隔>&limit=100` | 否 |
| 逐条详情（相关个股 `RelatedStocks`、板块 `BkjInfos`、摘要 `Summary`） | `GET https://baoer-api.xuangubao.com.cn/baoer_backend/api/pc/msg/<id>` | 否 |
| 批量行情（涨跌幅 `px_change_rate`，单位 %） | `GET https://api-ddc-wscn.xuangubao.com.cn/market/real?fields=prod_name,px_change_rate&prod_code=<代码,逗号分隔>` | 否 |

- **列表接口的 `stocks` 恒为空数组**（个股要登录才下发），所以个股必须走详情接口；详情接口约 0.14 秒/条，
  100 条约 15 秒，实测连发 20 次无失败。行情接口一次能查上百个代码，全部个股只需 **1 次**请求。
- 条目链接是 `/article/<id>`，用 `link_base` 拼；访问时服务端 302 到 `/zzd/article/<id>`，浏览器无感。
- `limit` 实测上限 100，**超过（如 200）会回落成默认 20 条**，不要调大。
- `subj_ids` 必须传且是真过滤（传不存在的 ID 返回 0 条）；本仓库用
  `679,581,779,517,781,983,894,821`（选股通早知道 / 脱水研报 / 盘中突发 / 脱水调研 / 涨价早知道 / 科创板早知道 / 闪电快评 / VIP）。
- `max_stocks`（默认 6）控制每条列出几只股票，超出显示「等 N 只」——「避雷早知道」单篇关联可达 52 只。
- **涨跌幅是生成那一刻的快照**，不是实时行情。Actions 在每日零点（北京时间）跑，那时 A 股休市，
  所以看到的是**上一交易日收盘**的涨跌幅；本机在盘中重跑则拿到盘中实时值。
- **正文仍需登录**（`Content` 字段返回「对不起，您没有这篇文章的阅读权限」），故 RSS 不出正文。
  详情接口的 `Summary` / `PreviewContent` 有公开摘要，需要时可在 `parse_xuangutong` 里顺手取。

## 五、本机使用
- **单源验证**：`python feeds/<name>/update.py`，只刷新该源，不影响其它源。
- **预览**：直接运行 `python feeds/<name>/update.py`，再打开生成的 `<name>.xml` 查看（`seedog_rss.bat` 已随源清理一并删除）。
- **推送刷新**：双击 `publish.bat` → 逐个运行各源更新脚本 → `git commit` → `git push`，Pages 自动更新。

## 六、kkys14 的 cookie 通道（已移除，原理存档）

### 原理（2026-11-14 实测结论）
- `/label/new.html` 是**服务端渲染**，不是 SPA：挑战通过后主文档直接返回完整 HTML（约 87KB、24 条 `a.v-item`）。
  监听全部网络请求只有 2 个 JSON（站点公告、广告位配置），**没有任何影片数据接口**。
- 裸直连 → HTTP 850 挑战页；挑战通过后浏览器拿到 `cdndefend_js_cookie`，该值**在有效期内可被 `urllib` 复用**
  （同一时段多轮会话取值一致，`expires=-1`），带上它直连即 200，且换任意 UA 都有效。
- **但值会轮换，且新铸出的值不一定可用**：17:00 铸的 `75CB7DA5…` 一小时后仍在生效；17:40 铸的 `1B23136A…`
  直连直接 850（同会话 `ctx.request.get()` 也 850，此时浏览器自身只拿到 1616 字节空白页）。
  因此判断 cookie 能否用于直连，唯一标准是「拿它请求一次，200 且页内有条目」。
- 站点有反调试跳转：约 **3.9 秒后页面自动跳往 `www.baidu.com`**。所以「等渲染后取 DOM」只有约 1 秒窗口，
  极易拿到百度页；走 cookie 直连则完全不受影响。这也是原先"提取 0 条"的真正原因（不是 SPA 未渲染）。

### 当前配置（feeds/kkys14/update.py 的 CONFIG 对应片段）
```json
"headers": {"Cookie": "${KKYS14_COOKIE}"},
"cookie_recovery": true,
"cookie_name": "cdndefend_js_cookie",
"cookie_wait": 4
```

cookie **不写进仓库**，通过环境变量 `KKYS14_COOKIE` 注入（值形如 `cdndefend_js_cookie=<45位值>`）：

| 运行环境 | 注入方式 |
|---|---|
| 本机 | `src/local_secrets.json`（已加入 `.gitignore`）：`{"KKYS14_COOKIE": "cdndefend_js_cookie=..."}`，生成器启动时自动载入 |
| GitHub Actions | 仓库 **Settings → Secrets and variables → Actions → New repository secret**，名称 `KKYS14_COOKIE`；`kkys14.yml` 已把它作为同名环境变量传入 |

> 环境变量缺失时日志会打印 `⚠️ 环境变量未设置：KKYS14_COOKIE`，并尝试用浏览器刷新 cookie；CI 未装 playwright 时该源被跳过、旧 feed 保留。

### cookie 失效了怎么换
现象：日志出现 `⚠️ 直连结果无效（HTTP Error 850）`，随后自动刷新重连。**自愈不是保险**——
它要求「浏览器还能过挑战」且「新铸出的值能被 urllib 复用」，两条都可能不成立（实测 17:40 铸的新值直连 850）。
自愈失败时该源会被跳过、旧 `kkys14.xml` 保留，订阅不中断。手工更新三步：
1. 浏览器打开 `https://www.kkys14.com/label/new.html`，等页面出内容；
2. F12 → Application → Cookies → `https://www.kkys14.com` → 复制 `cdndefend_js_cookie` 的值，拼成
   `cdndefend_js_cookie=<值>`，写进本机 `src/local_secrets.json` 的 `KKYS14_COOKIE`；
   云端则到 **Settings → Secrets → KKYS14_COOKIE** 更新为同一字符串；
3. **立刻验证**：`curl -H "Cookie: cdndefend_js_cookie=<值>" "https://www.kkys14.com/label/new.html"`，
   返回 200 且页内有 `class="v-item"` 才算换成功（只看到 200 不算，850 也是能收到响应的）。

> 辅助脚本：`test/probe_kkys14_cookie_stability.py`（批量取 cookie 并校验一致性与可用性）、
> `test/probe_kkys14_timeline.py`（复现页面跳转时序）、`test/verify_kkys14_pure_http.py`（验证纯 HTTP 通道）。

### 为什么不再用 fetch:"browser"
浏览器通道要与「3.9 秒跳百度」抢时间，站点一改跳转时机就失效；cookie 通道 1 秒完成，CI 也不必装 chromium。
`fetch:"browser"` 能力仍保留在生成器中，供其他 SPA 站点使用。

## 七、配置项与注意事项
- 每个 `feeds/<name>/update.py` 的 `CONFIG` 自带 `ua` / `timeout`（从原 `sources.json` 顶层复制）；`sources.json` 只作旧全量模式快照。
- 站点改版（条目标签变化）会使提取失效；脚本会因此跳过该源、保留旧 feed，需同步更新对应正则。
- `.workbuddy/` 含本地记忆，已被 `.gitignore` 排除，不会上传到公开仓库。
- 豆瓣评分为 0 表示站点尚未收录，已统一显示为「暂无」。
