# -*- coding: utf-8 -*-
"""
单源更新脚本：yszzq
==========================================
一个信息源一个脚本：本文件只含 yszzq 这一源的配置，不读 sources.json。
更新频率：每天北京时间 00:25（workflow: yszzq.yml）；频率由该源工作流单独维护，不写在本脚本里。
用法：python feeds/yszzq/update.py
输出：<仓库根>/yszzq.xml（由 src/generate_feed.py 的 run_one 写入）
说明：src/generate_feed.py 是共享引擎，只负责抓取/解析/RSS 构建；本脚本是该源唯一入口。
"""

# ===================== 参数配置区（只放这一个源） =====================
CONFIG = {'name': 'yszzq',
 'parser': 'generic',
 'url': 'https://www.yszzq.com/ziyuan/web/19_0_0_0_newstime_0.html',
 'base': 'https://www.yszzq.com',
 'feed_title': '影视站长圈 资源站官网 最近更新',
 'feed_desc': '影视站长圈（yszzq.com）影视资源采集官网列表，按「最新采集」排序的 RSS 订阅源（本地生成）。',
 'ttl': 60,
 'item_block': '(<a href="https://www\\.yszzq\\.com/ziyuan/web/\\d+\\.html"[^>]*>.*?</a>)',
 'fields': {'link': {'pattern': 'href="([^"]+)"', 'group': 1, 'abs': True},
            'poster': {'pattern': '<img[^>]*src="([^"]+)"', 'group': 1, 'abs': True},
            'title': {'pattern': '<h2>(?:<span[^>]*>.*?</span>)?\\s*(.*?)</h2>',
                      'group': 1,
                      'strip_tags': True},
            'meta': {'pattern': '<p>(.*?)</p>', 'group': 1, 'strip_tags': True}},
 'template': '<div style="font-family:sans-serif;line-height:1.6;"><a href="{link}" target="_blank"><img '
             'src="{poster}" alt="{title}" style="max-width:120px;float:left;margin:0 12px 8px '
             '0;border-radius:6px;"></a><p style="margin:0 0 6px;"><b><a href="{link}" '
             'target="_blank">{title}</a></b></p><p style="margin:0 0 6px;color:#555;">{meta}</p><div '
             'style="clear:both;"></div></div>',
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
