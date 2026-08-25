#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
read_zotero_paper.py — 从 A 电脑 Zotero 库读取论文（搜索 / 下载 PDF / 提取全文）

链路：zotero MCP(23000 隧道) 拿元数据+附件路径 → HTTP 文件服务(28080) 下载 PDF
      → pymupdf 提取全文 → 输出到 论文pdf/ 目录

依赖：pymupdf（pip install pymupdf）
用法（在项目根目录）：
  # 1) 搜索论文（默认返回 10 条，可用 --limit）
  python -B read_zotero_paper.py --query "rice mapping"

  # 2) 按 item key 读论文（下载 PDF + 提取全文到 论文pdf/）
  python -B read_zotero_paper.py --key FYCN2QCM

  # 3) 只下载 PDF 不提取文本
  python -B read_zotero_paper.py --key FYCN2QCM --pdf-only

  # 4) 结构化搜索（标题/作者/年份等字段，见 zotero_advanced_search 语法）
  python -B read_zotero_paper.py --key FYCN2QCM \
      --adv '{"conditions":[{"field":"title","operation":"contains","value":"rice"}],"limit":50}'
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

MCP_BASE = 'http://localhost:23000/mcp'      # zotero-mcp（经隧道到 A:23001）
FILE_BASE = 'http://localhost:28080/'         # A 的 storage 文件服务（经隧道）
NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # 禁用环境代理

DEFAULT_OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '论文pdf')


def mcp_call(sid, method, params=None, rid=1):
    body = {'jsonrpc': '2.0', 'id': rid, 'method': method}
    if params:
        body['params'] = params
    req = urllib.request.Request(MCP_BASE, data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json',
                                          'Accept': 'application/json, text/event-stream',
                                          'Mcp-Session-Id': sid})
    with NO_PROXY.open(req, timeout=300) as r:
        return r.read().decode('utf-8', 'replace')


def init_session():
    req = urllib.request.Request(MCP_BASE, data=json.dumps({
        'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
        'params': {'protocolVersion': '2025-03-26', 'capabilities': {},
                   'clientInfo': {'name': 'read_zotero_paper', 'version': '1.0'}}}).encode(),
        headers={'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'})
    with NO_PROXY.open(req, timeout=20) as r:
        sid = r.headers.get('Mcp-Session-Id')
    mcp_call(sid, 'notifications/initialized')
    return sid


def tool_text(raw):
    """从 tools/call 的 SSE 响应里提取 text 内容"""
    for line in raw.splitlines():
        if line.startswith('data: '):
            try:
                d = json.loads(line[6:])
                for c in d.get('result', {}).get('content', []):
                    if c.get('type') == 'text':
                        return c['text']
            except Exception:
                continue
    return ''


def search(sid, query, limit=10):
    raw = mcp_call(sid, 'tools/call',
                   {'name': 'zotero_search_items', 'arguments': {'query': query}}, rid=2)
    return tool_text(raw)


def advanced_search(sid, cond_json, limit=50):
    cond = json.loads(cond_json) if isinstance(cond_json, str) else cond_json
    cond.setdefault('limit', limit)
    raw = mcp_call(sid, 'tools/call',
                   {'name': 'zotero_advanced_search', 'arguments': cond}, rid=2)
    return tool_text(raw)


def get_attachment_path(sid, item_key):
    raw = mcp_call(sid, 'tools/call',
                   {'name': 'zotero_get_attachment_path', 'arguments': {'item_key': item_key}}, rid=2)
    return tool_text(raw)


def download_pdf(local_path, out_dir):
    """本地路径 → HTTP URL → 下载 PDF"""
    prefix = os.environ.get('ZOTERO_DATA_DIR', '')  # Zotero 数据目录，见 config.env
    rel = local_path.replace('`', '')
    if prefix:
        rel = rel.replace(prefix.replace('\\', '/') + '/storage/', '') \
                 .replace(prefix + '\\storage\\', '')
    rel = rel.replace('\\', '/')
    url = FILE_BASE + urllib.parse.quote(rel, safe='/')
    req = urllib.request.Request(url, headers={'User-Agent': 'read_zotero_paper'})
    with NO_PROXY.open(req, timeout=120) as r:
        data = r.read()
    if not data.startswith(b'%PDF'):
        raise RuntimeError(f'不是 PDF 文件（头={data[:8]}），url={url}')
    # 文件名取 PDF 原名
    fname = os.path.basename(rel)
    pdf_path = os.path.join(out_dir, fname)
    with open(pdf_path, 'wb') as f:
        f.write(data)
    return pdf_path, url


def extract_text(pdf_path):
    import pymupdf
    doc = pymupdf.open(pdf_path)
    text = ''
    for page in doc:
        text += f'\n===== p{page.number + 1} =====\n' + page.get_text()
    txt_path = os.path.splitext(pdf_path)[0] + '.txt'
    with open(txt_path, 'w', encoding='utf-8') as f:
        f.write(text)
    return txt_path, len(doc), len(text)


def main():
    ap = argparse.ArgumentParser(description='读取 A 电脑 Zotero 库论文（搜索/下载/全文）')
    ap.add_argument('--query', help='关键词搜索（zotero_search_items）')
    ap.add_argument('--adv', help='结构化搜索 JSON（zotero_advanced_search conditions）')
    ap.add_argument('--key', help='item key 读论文全文')
    ap.add_argument('--limit', type=int, default=10, help='搜索返回条数')
    ap.add_argument('--pdf-only', action='store_true', help='只下载 PDF 不提取文本')
    ap.add_argument('--out', default=DEFAULT_OUT, help='输出目录（默认 水稻识别/论文pdf）')
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    sid = init_session()
    print(f'[session] zotero MCP connected')

    if args.query or args.adv:
        txt = advanced_search(sid, args.adv) if args.adv else search(sid, args.query, args.limit)
        print(txt if txt else '(无结果)')
        return

    if not args.key:
        ap.error('需提供 --query/--adv 或 --key')
        return

    print(f'[attach] get_attachment_path({args.key}) ...')
    att = get_attachment_path(sid, args.key)
    m = re.search(r'Local path:\s*`([^`]+)`', att)
    if not m:
        print('[!!] 未找到 PDF 附件路径，附件信息如下：')
        print(att)
        return 1
    local_path = m.group(1)

    print(f'[download] {local_path}')
    pdf_path, url = download_pdf(local_path, args.out)
    print(f'[pdf] {os.path.basename(pdf_path)} -> {pdf_path} ({os.path.getsize(pdf_path):,} B)')

    if args.pdf_only:
        return 0

    txt_path, pages, chars = extract_text(pdf_path)
    print(f'[txt] {pages} 页 / {chars:,} 字符 -> {txt_path}')
    print('完成。全文可用于总结沉淀。')


if __name__ == '__main__':
    sys.exit(main())
