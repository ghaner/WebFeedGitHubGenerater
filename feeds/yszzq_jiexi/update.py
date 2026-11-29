# -*- coding: utf-8 -*-
"""
单源更新脚本：yszzq_jiexi
==========================================
一个信息源一个脚本：本文件只含 yszzq_jiexi 这一源的配置，不读 sources.json。
更新频率：每天北京时间 02:25（workflow: yszzq_jiexi.yml）；频率由该源工作流单独维护，不写在本脚本里。
用法：python feeds/yszzq_jiexi/update.py
输出：<仓库根>/yszzq_jiexi.xml（由 src/generate_feed.py 的 run_one 写入）
说明：src/generate_feed.py 是共享引擎，只负责抓取/解析/RSS 构建；本脚本是该源唯一入口。
"""

# ===================== 参数配置区（只放这一个源） =====================
CONFIG = {'name': 'yszzq_jiexi',
 'parser': 'generic',
 'url': 'https://www.yszzq.com/ziyuan/jiexi/21_0_0_newstime_0.html',
 'base': 'https://www.yszzq.com',
 'feed_title': '影视站长圈 解析接口 最近更新',
 'feed_desc': '影视站长圈（yszzq.com）影视解析接口列表，按「最新排序」的 RSS 订阅源（本地生成）。',
 'ttl': 60,
 'exclude': {'field': 'status', 'values': ['失效']},
 'item_block': '(<article[^>]*>\\s*<a '
               'href="https://www\\.yszzq\\.com/ziyuan/jiexi/\\d+\\.html">.*?</a></article>)',
 'fields': {'link': {'pattern': 'href="([^"]+)"', 'group': 1, 'abs': True},
            'title': {'pattern': '<h2>(?:<span[^>]*>.*?</span>)?\\s*(.*?)</h2>',
                      'group': 1,
                      'strip_tags': True},
            'status': {'pattern': '<h2><span[^>]*>(.*?)</span>', 'group': 1, 'strip_tags': True},
            'fee': {'pattern': '<p>(.*?)</p>', 'group': 1, 'strip_tags': True},
            'api': {'pattern': '<p>.*?</p>\\s*<p>(.*?)</p>', 'group': 1, 'strip_tags': True},
            'fmt': {'pattern': '<p>.*?</p>\\s*<p>.*?</p>\\s*<p>(.*?)</p>', 'group': 1, 'strip_tags': True}},
 'template': '<div style="font-family:sans-serif;line-height:1.6;"><p style="margin:0 0 6px;"><b><a '
             'href="{link}" target="_blank">{title}</a></b><span style="color:#888;font-size:12px;"> '
             '{status}</span></p><p style="margin:0 0 6px;color:#555;">解析地址：<code>{api}</code></p><p '
             'style="margin:0;color:#888;">{fee} · {fmt}</p></div>',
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
