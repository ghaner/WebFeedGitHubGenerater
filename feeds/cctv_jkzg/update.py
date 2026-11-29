# -*- coding: utf-8 -*-
"""
单源更新脚本：cctv_jkzg
==========================================
一个信息源一个脚本：本文件只含 cctv_jkzg 这一源的配置，不读 sources.json。
更新频率：每周一北京时间 09:25（workflow: cctv_jkzg.yml）；频率由该源工作流单独维护，不写在本脚本里。
用法：python feeds/cctv_jkzg/update.py
输出：<仓库根>/cctv_jkzg.xml（由 src/generate_feed.py 的 run_one 写入）
说明：src/generate_feed.py 是共享引擎，只负责抓取/解析/RSS 构建；本脚本是该源唯一入口。
"""

# ===================== 参数配置区（只放这一个源） =====================
CONFIG = {'name': 'cctv_jkzg',
 'parser': 'json',
 'url': 'https://api.cntv.cn/NewVideo/getVideoListByColumn?id=TOPC1718343404927731&n=50&sort=desc&p=1&d=&mode=0&serviceId=tvcctv',
 'base': 'https://tv.cctv.com',
 'feed_title': 'CCTV《健康中国》最新节目',
 'feed_desc': '中央电视台《健康中国》栏目最新节目列表（CCTV 官方栏目接口，本地生成，含播出时间与节目简介）。',
 'feed_link': 'https://tv.cctv.com/lm/jkzg/index.shtml',
 'ttl': 720,
 'tz': '+0800',
 'items_path': 'data.list',
 'fields': {'link': {'key': 'url', 'abs': True},
            'title': {'key': 'title', 'strip_tags': True},
            'poster': {'key': 'image', 'abs': True},
            'brief': {'key': 'brief', 'strip_tags': True},
            'length': {'key': 'length'},
            'date': {'key': 'time', 'date': '%Y-%m-%d %H:%M:%S'}},
 'template': '<div style="font-family:sans-serif;line-height:1.6;"><a href="{link}" target="_blank"><img '
             'src="{poster}" alt="{title}" style="max-width:160px;float:left;margin:0 12px 8px '
             '0;border-radius:6px;"></a><p style="margin:0 0 6px;"><b><a href="{link}" '
             'target="_blank">{title}</a></b></p><p style="margin:0 0 6px;color:#555;">{brief}</p><p '
             'style="margin:0;color:#888;">播出：{date} · 时长：{length}</p><div style="clear:both;"></div></div>',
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
