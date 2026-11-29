# -*- coding: utf-8 -*-
"""
单源更新脚本：seedog
==========================================
一个信息源一个脚本：本文件只含 seedog 这一源的配置，不读 sources.json。
更新频率：每天北京时间 00:00（workflow: seedog.yml）；频率由该源工作流单独维护，不写在本脚本里。
用法：python feeds/seedog/update.py
输出：<仓库根>/seedog.xml（由 src/generate_feed.py 的 run_one 写入）
说明：src/generate_feed.py 是共享引擎，只负责抓取/解析/RSS 构建；本脚本是该源唯一入口。
"""

# ===================== 参数配置区（只放这一个源） =====================
CONFIG = {'name': 'seedog',
 'parser': 'seedog',
 'note': 'Cloudflare 按 IP 信誉挑战：本地/CI 出口直连均 403 挑战页，真实浏览器 JS 一次即过（实测 20 条）。改用 fetch:browser '
         '只对本源开浏览器，内容、解析规则、订阅地址不变。',
 'fetch': 'browser',
 'wait_selector': '.cover',
 'settle': 2,
 'url': 'https://seedog.cc/?order=update',
 'base': 'https://seedog.cc',
 'feed_title': 'SeedHub 最近更新（影视&动漫）',
 'feed_desc': 'SeedHub 影视&动漫分享站，按「最近更新」排序的影片 RSS 订阅源（本地生成，绕开 Cloudflare）。',
 'ttl': 60,
 'template': '<div style="font-family:sans-serif;line-height:1.6;"><a href="{link}" target="_blank"><img '
             'src="{poster}" alt="{title}" style="max-width:120px;float:left;margin:0 12px 8px '
             '0;border-radius:6px;"></a><p style="margin:0 0 6px;"><b><a href="{link}" '
             'target="_blank">{title}</a></b></p><p style="margin:0 0 6px;color:#555;">{meta}</p><p '
             'style="margin:0 0 6px;color:#555;">{cats}</p><p style="margin:0;color:#888;">豆瓣评分: <a '
             'href="{douban}" target="_blank">{rate}</a></p><div style="clear:both;"></div></div>',
 'headless': False,
 'max_wait': 90,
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
