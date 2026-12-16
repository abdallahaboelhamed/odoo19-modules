#!/usr/bin/env python3
"""Build full guide PDFs from <app>_en.md and <app>_ar.md.  Usage: build_pdf.py construction|real_estate|trucki"""
import re, sys, html, subprocess, os
D = '/opt/odoo19/custom/guides'
OUT = '/home/abdallah/Documents/app_guides'
TITLES = {
    'construction': ('Construction Management', 'إدارة المقاولات'),
    'real_estate': ('Real Estate', 'العقارات'),
    'trucki': ('Trucki — Heavy Truck Transportation', 'تروكي (نقليات) — نقل الشاحنات الثقيلة'),
    'hospital': ('Hospital Management', 'إدارة المستشفى'),
}

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<i>\1</i>', t)
    t = re.sub(r'`(.+?)`', r'<code>\1</code>', t)
    return t

def render_list(items):
    """items: list of (depth, kind, start, text, cont). Returns nested HTML."""
    out = []
    stack = []   # list of kinds currently open
    li_open = []
    for depth, kind, start, text in items:
        depth = min(depth, 1)
        while len(stack) > depth + 1:
            if li_open.pop(): out.append('</li>')
            out.append('</%s>' % stack.pop())
        if len(stack) == depth + 1 and stack[-1] != kind:
            if li_open.pop(): out.append('</li>')
            out.append('</%s>' % stack.pop())
        if len(stack) == depth:          # open a new list at this depth
            tag = '<ol start="%d">' % start if (kind == 'ol' and start > 1) else '<%s>' % kind
            out.append(tag); stack.append(kind); li_open.append(False)
        else:                            # new sibling item: close previous li
            if li_open[-1]: out.append('</li>')
        out.append('<li>%s' % inline(text)); li_open[-1] = True
    while stack:
        if li_open.pop(): out.append('</li>')
        out.append('</%s>' % stack.pop())
    return ''.join(out)

def conv(md, prefix):
    out, toc = [], []
    items = []
    n2 = 0
    def flush():
        nonlocal items
        if items: out.append(render_list(items)); items = []
    for line in md.split('\n'):
        s = line.rstrip()
        if not s.strip():
            flush(); continue
        if s.startswith('### '):
            flush(); out.append('<h3>%s</h3>' % inline(s[4:])); continue
        if s.startswith('## '):
            flush(); n2 += 1
            aid = '%s%d' % (prefix, n2); toc.append((aid, s[3:].strip()))
            out.append('<h2 id="%s">%s</h2>' % (aid, inline(s[3:]))); continue
        if s.startswith('# '):
            continue
        m = re.match(r'^(\s*)(\d+)\.\s+(.*)', s)
        b = re.match(r'^(\s*)[-\u2022*]\s+(.*)', s)
        if m:
            items.append((1 if len(m.group(1)) >= 2 else 0, 'ol', int(m.group(2)), m.group(3))); continue
        if b:
            items.append((1 if len(b.group(1)) >= 2 else 0, 'ul', 1, b.group(2))); continue
        if items and s.startswith(' '):
            d, k, st, t = items[-1]; items[-1] = (d, k, st, t + ' ' + s.strip()); continue
        flush(); out.append('<p>%s</p>' % inline(s.strip()))
    flush()
    return '\n'.join(out), toc

CSS = '''
@page{size:A4;margin:0}
body{font-family:"DejaVu Sans",sans-serif;font-size:11.5px;line-height:1.6;color:#222;margin:0}
.cover{height:277mm;padding:60mm 22mm 0 22mm;page-break-after:always;background:#fff}
.cover .bar{height:8px;background:#0b4f7a;width:120px;margin-bottom:22px}
.cover h1{font-size:34px;color:#0b4f7a;border:0;margin:0 0 10px 0}
.cover h2{font-size:20px;color:#555;font-weight:normal;margin:0 0 40px 0;border:0}
.cover .sub{font-size:14px;color:#777}
.part{padding:18mm 18mm 14mm 18mm}
.pb{page-break-before:always}
h1{font-size:24px;color:#0b4f7a;border-bottom:3px solid #0b4f7a;padding-bottom:6px;margin-top:0}
h2{font-size:17px;color:#0b4f7a;margin:22px 0 6px;border-bottom:1px solid #cfd8e0;padding-bottom:3px;page-break-after:avoid}
h3{font-size:13px;color:#134e78;margin:14px 0 4px;page-break-after:avoid}
p{margin:5px 0}
ol,ul{padding-inline-start:22px;margin:4px 0}li{margin-bottom:4px;page-break-inside:avoid}
ul ul,ol ul,ul ol{margin:2px 0}
ol.toc{list-style:none;padding:0}.toc a{color:#222;text-decoration:none}.toc li{margin-bottom:3px}
.rtl{direction:rtl;text-align:right;font-family:"Noto Sans Arabic","DejaVu Sans",sans-serif;font-size:12.5px;line-height:1.8}
.rtl ol,.rtl ul{padding-inline-start:26px;padding-inline-end:0}
.rtl h1,.rtl h2,.rtl h3{font-family:"Noto Sans Arabic","DejaVu Sans",sans-serif}
code{background:#f0f0f0;padding:0 3px;font-size:10.5px}
'''

def build(app):
    en = open('%s/%s_en.md' % (D, app), encoding='utf-8').read()
    ar = open('%s/%s_ar.md' % (D, app), encoding='utf-8').read()
    en_t, ar_t = TITLES[app]
    en_html, en_toc = conv(en, 'e')
    ar_html, ar_toc = conv(ar, 'a')
    def toc(items, title):
        return '<h2 style="border:0">%s</h2><ol class="toc">%s</ol>' % (title, ''.join('<li><a href="#%s">%s</a></li>' % (i, inline(t)) for i, t in items))
    doc = '''<html><head><meta charset="utf-8"><style>%s</style></head><body>
<div class="cover"><div class="bar"></div><h1>%s</h1><h2>%s</h2>
<div class="sub">User Guide &middot; دليل المستخدم<br/>Odoo 19</div></div>
<div class="part">%s</div>
<div class="part pb">%s</div>
<div class="part pb rtl">%s</div>
<div class="part pb rtl">%s</div>
</body></html>''' % (CSS, html.escape(en_t), ar_t, toc(en_toc, 'Contents'), en_html,
                    toc(ar_toc, 'المحتويات'), ar_html)
    # The English body starts after the contents page; Arabic likewise.
    h = '/tmp/claude-1000/s/384373992373/scratchpad/full_%s.html' % app
    open(h, 'w', encoding='utf-8').write(doc)
    os.makedirs(OUT, exist_ok=True)
    out = '%s/%s_FULL_guide.pdf' % (OUT, app)
    r = subprocess.run(['wkhtmltopdf', '--quiet', '--enable-local-file-access', '-s', 'A4', '-T', '0', '-B', '14', '-L', '0', '-R', '0',
                        '--footer-center', '[page]', '--footer-font-size', '8', '--footer-spacing', '4', h, out],
                       capture_output=True, text=True)
    print(app, r.returncode, r.stderr[:300], out)

if __name__ == '__main__':
    for a in sys.argv[1:]: build(a)
