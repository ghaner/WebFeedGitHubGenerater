# -*- coding: utf-8 -*-
"""
单源更新脚本：kkys14
==========================================
一个信息源一个脚本：本文件只含 kkys14 这一源的配置，不读 sources.json。
更新频率：每天北京时间 00:30（workflow: kkys14.yml）；频率由该源工作流单独维护，不写在本脚本里。
用法：python feeds/kkys14/update.py
输出：<仓库根>/kkys14.xml（由 src/generate_feed.py 的 run_one 写入）
说明：src/generate_feed.py 是共享引擎，只负责抓取/解析/RSS 构建；本脚本是该源唯一入口。
"""

# ===================== 参数配置区（只放这一个源） =====================
CONFIG = {'name': 'kkys14',
 'parser': 'generic',
 'enabled': True,
 'note': 'cookie 通道：cdndefend 挑战发放静态 cookie，带该 cookie 直连即 200（实测 1.06 秒 / 24 条，不校验 UA）。站点有反调试跳转（约 3.9 '
         '秒跳百度），故不走 DOM 渲染。cookie 被轮换时 cookie_recovery 会用浏览器自动刷新一次再重连。',
 'limit': 40,
 'url': 'https://www.kkys14.com/label/new.html',
 'base': 'https://www.kkys14.com',
 'headers': {'Cookie': '${KKYS14_COOKIE}'},
 'cookie_recovery': True,
 'cookie_name': 'cdndefend_js_cookie',
 'cookie_wait': 4,
 'feed_title': 'KKYS14 可可影视 最近更新',
 'feed_desc': '可可影视（kkys14.com）今日更新影片 RSS，用静态 cookie 直连绕开 cdndefend JS 挑战。',
 'ttl': 60,
 'item_block': '<a href="[^"]+" class="v-item">.*?</a>',
 'fields': {'link': {'pattern': '<a href="([^"]+)" class="v-item">', 'group': 1, 'abs': True},
            'poster': {'pattern': 'data-original="(/vod\\d+/vod/[^"]+)"',
                       'group': 1,
                       'abs': True,
                       'base': 'https://vres.wkcyvs.cn'},
            'title': {'pattern': '<div class="v-item-title">([^<]+)</div>', 'group': 1, 'strip_tags': True},
            'meta': {'pattern': '<div class="v-item-top-left">\\s*<span>([^<]*)</span>',
                     'group': 1,
                     'strip_tags': True},
            'cats': {'pattern': '<div class="v-item-bottom">\\s*<span>([^<]*)</span>',
                     'group': 1,
                     'strip_tags': True}},
 'template': '<div style="font-family:sans-serif;line-height:1.6;"><a href="{link}" target="_blank"><img '
             'src="{poster}" alt="{title}" style="max-width:120px;float:left;margin:0 12px 8px '
             '0;border-radius:6px;"></a><p style="margin:0 0 6px;"><b><a href="{link}" '
             'target="_blank">{title}</a></b></p><p style="margin:0 0 6px;color:#555;">{meta}</p><p '
             'style="margin:0 0 6px;color:#888;">{cats}</p><div style="clear:both;"></div></div>',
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
