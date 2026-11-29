# -*- coding: utf-8 -*-
"""
单源更新脚本：xuangutong
==========================================
一个信息源一个脚本：本文件只含 xuangutong 这一源的配置，不读 sources.json。
更新频率：每天北京时间 00:35（workflow: xuangutong.yml）；频率由该源工作流单独维护，不写在本脚本里。
用法：python feeds/xuangutong/update.py
输出：<仓库根>/xuangutong.xml（由 src/generate_feed.py 的 run_one 写入）
说明：src/generate_feed.py 是共享引擎，只负责抓取/解析/RSS 构建；本脚本是该源唯一入口。
"""

# ===================== 参数配置区（只放这一个源） =====================
CONFIG = {'name': 'xuangutong',
 'parser': 'xuangutong',
 'note': '页面 /jingxuan 是 Nuxt SSR，但「精选更新」列表对未登录用户只渲染登录提示，DOM 里拿不到条目，改走公开接口。列表接口 featured 的 stocks '
         '恒为空（个股要登录才下发），故用 detail_url 逐条取 RelatedStocks 与 BkjInfos，再用 market_url '
         '一次批量查涨跌幅。正文需登录，只出标题/栏目/板块/个股。',
 'url': 'https://baoer-api.xuangubao.com.cn/api/v6/message/featured?subj_ids=679,581,779,517,781,983,894,821&limit=100',
 'headers': {'Referer': 'https://xuangutong.com.cn/jingxuan'},
 'feed_title': '选股通 精选更新',
 'feed_desc': '选股通（xuangutong.com.cn）「精选」栏目最新内容：选股通早知道、脱水研报、盘中突发、脱水调研等系列，含关联板块与相关个股涨跌幅，按发布时间倒序（本地生成）。',
 'feed_link': 'https://xuangutong.com.cn/jingxuan',
 'ttl': 60,
 'limit': 100,
 'tz': '+0800',
 'items_path': 'data.messages',
 'link_base': 'https://xuangutong.com.cn/article/',
 'detail_url': 'https://baoer-api.xuangubao.com.cn/baoer_backend/api/pc/msg/{id}',
 'market_url': 'https://api-ddc-wscn.xuangubao.com.cn/market/real?fields=prod_name,px_change_rate&prod_code={codes}',
 'max_stocks': 6,
 'template': '<div style="font-family:sans-serif;line-height:1.6;"><p style="margin:0;"><b><a href="{link}" '
             'target="_blank">{title}</a></b></p><p style="margin:6px 0 '
             '0;color:#888;font-size:13px;">{meta}</p><p style="margin:2px 0 '
             '0;color:#444;font-size:13px;">相关个股：{stocks}</p></div>',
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
