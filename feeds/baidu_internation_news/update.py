# -*- coding: utf-8 -*-
"""
单源更新脚本：baidu_internation_news
==========================================
一个信息源一个脚本：本文件只含 baidu_internation_news 这一源的配置，不读 sources.json。
更新频率：每 2 小时（workflow: baidu_internation_news.yml）；频率由该源工作流单独维护，不写在本脚本里。
用法：python feeds/baidu_internation_news/update.py
输出：<仓库根>/baidu_internation_news.xml（由 src/generate_feed.py 的 run_one 写入）
说明：src/generate_feed.py 是共享引擎，只负责抓取/解析/RSS 构建；本脚本是该源唯一入口。
"""

# ===================== 参数配置区（只放这一个源） =====================
CONFIG = {'name': 'baidu_internation_news',
 'parser': 'json',
 'note': '页面 top.baidu.com/board?tab=internation_news 是 SSR，数据同时内嵌在 s-data 注释里；公开接口 '
         '/api/board?tab=internation_news 直连返回 30 条，无挑战、无需 cookie/browser。',
 'template_name': '豆包新闻分析',
 'url': 'https://top.baidu.com/api/board?tab=internation_news',
 'base': 'https://top.baidu.com',
 'feed_title': '百度热搜 国际榜',
 'feed_desc': '百度热搜「国际榜」最新 30 条，含榜单标题、摘要与配图（本地生成，走百度公开接口）。',
 'feed_link': 'https://top.baidu.com/board?tab=internation_news',
 'ttl': 60,
 'items_path': 'data.cards.0.content',
 'fields': {'link': {'key': 'url'},
            'title': {'key': 'word', 'strip_tags': True},
            'poster': {'key': 'img', 'abs': True},
            'desc': {'key': 'desc', 'strip_tags': True}},
 'template': '<div class="img-box"><img src=\'{poster}\' class="thumb" alt=\'{title}\'><span '
             'class="img-desc-bottom-block">{title}</span></div><style>.img-box{{position:relative;display:inline-block;overflow:hidden;max-width:100%;}}.thumb{{width:100%;height:auto;object-fit:cover;display:block;vertical-align:middle;}}.img-desc-bottom-block{{position:absolute;top:8px;/* '
             '这里从 bottom 改为 top，文字显示在图片上方 '
             '*/left:8px;right:8px;color:#ffdd22;font-size:18px;font-weight:bold;text-shadow:1px 1px 3px '
             'rgba(0,0,0,0.85),-1px -1px 3px '
             'rgba(0,0,0,0.85);text-align:center;word-wrap:break-word;}}</style><div>{desc}</div><div><a '
             'href="https://www.doubao.com/chat/url-action?action={{%22pluginId%22:%22Send_Message%22,%22payload%22:{{%22text%22:%22{title}%22}}}}" '
             'target="_blank">概况</a><a '
             'href="https://www.doubao.com/chat/url-action?action={{%22pluginId%22:%22Send_Message%22,%22payload%22:{{%22text%22:%22新闻事件“{title}”的六要素（Who '
             '何人：事件主体，谁；What 何事：发生了什么事；When 何时：发生时间；Where 何地：发生地点；Why 何故：发生原因；How 如何：经过、过程、怎么样）。%22}}}}" '
             'target="_blank">5W1H</a><a '
             'href="https://www.doubao.com/chat/url-action?action={{%22pluginId%22:%22Send_Message%22,%22payload%22:{{%22text%22:%22新闻事件“{title}”的时间轴。%22}}}}" '
             'target="_blank">时间轴</a><a '
             'href="https://www.doubao.com/chat/url-action?action={{%22pluginId%22:%22Send_Message%22,%22payload%22:{{%22text%22:%22新闻事件“{title}”的信源溯源，包括公共媒体及自媒体，剔除衍生信源，最早信源的链接（包括文字链接、图片链接、视频链接）及相关交叉验证链接。%22}}}}" '
             'target="_blank">信源</a><a '
             'href="https://www.doubao.com/chat/url-action?action={{%22pluginId%22:%22Send_Message%22,%22payload%22:{{%22text%22:%22新闻事件“{title}”的相关方声音及有关评论（社会舆论、新闻评论、新闻调查、专业解读、专业研究）。%22}}}}" '
             'target="_blank">评论</a><a '
             'href="https://www.doubao.com/chat/url-action?action={{%22pluginId%22:%22Send_Message%22,%22payload%22:{{%22text%22:%22新闻事件“{title}”的影响。%22}}}}" '
             'target="_blank">影响</a></div>',
 'ua': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 '
       'Safari/537.36',
 'timeout': 40}

# ===================== 入口 =====================
import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
import generate_feed  # noqa: E402

# ===================== 代码区（本源专用解析器写在这里，并登记到 PARSERS） =====================

# ===================== 出口 =====================
if __name__ == "__main__":
    generate_feed.run_one(CONFIG)
