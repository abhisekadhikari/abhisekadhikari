#!/usr/bin/env python3
"""Draws every card of the profile README into img/, with subsets of the fonts embedded so GitHub shows the real type.

Run:  pip install 'fonttools[woff]' && python cards.py
The token comes from GH_TOKEN, or from `gh auth token` when run locally. A GitHub Action reruns this every night so the
numbers stay current. All the words, links and the stack live here; README.md only places the images.
"""
import datetime as dt
import functools
import json
import os
import re
import subprocess
import urllib.request
from base64 import b64encode
from html import unescape
from io import BytesIO
from math import exp
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

LOGIN = 'abhisekadhikari'
W = 1000          # every card is drawn 1000 wide; the README scales it to the column
X0, X1 = 48, 952  # content edges

BG, RULE, EDGE = '#0b0f1a', '#121a2c', '#1f2839'
TILE, TILE_EDGE = '#111729', '#232c42'
INK, SUB, MUTED = '#eef1f7', '#a3acc2', '#76809a'
MINT, ON_MINT, CORAL = '#4ef0b8', '#06251b', '#ff7a59'
HEAT = ['#151c2e', '#113a33', '#156655', '#22a184', MINT]

# class -> (CSS family, file). Both are SIL Open Font License, see fonts/.
FONTS = {'d': ('Bricolage', 'fonts/BricolageGrotesque.woff2'), 'm': ('Geist Mono', 'fonts/GeistMono.woff2')}
ALWAYS = '0123456789,.%'  # always embedded, so a changed number rarely changes the font bytes

BUTTONS = [('spacedrevision', 'spacedrevision.com', True), ('site', 'abhitech.me', False), ('linkedin', 'LinkedIn', False),
           ('x', 'X', False), ('medium', 'Medium', False), ('email', 'Email', False)]
FEATURES = ['Course-based learning', 'Flashcards on a spaced-repetition schedule', 'MCQ practice engine',
            'Community discussions', 'Subscriptions and course sales', 'Progress tracking and analytics']
HIGHLIGHTS = [
    ('FINANCE', 'Double-entry accounting engine',
     'Accrual revenue recognition, GST compliance, deferred revenue schedules, refunds and adjustments. PostgreSQL and FastAPI.'),
    ('ANALYTICS', 'Self-hosted product analytics',
     'PostHog on Oracle Cloud for funnels, retention and event-level behaviour across web and mobile.'),
    ('MOBILE', 'Mobile performance',
     'Native Kotlin modules around React Native bottlenecks, faster cold starts, offline-first SQLite with WatermelonDB.'),
    ('INFRASTRUCTURE', 'Multi-cloud infrastructure',
     'AWS and Oracle Cloud with Docker, NGINX reverse proxies, Cloudflare R2 for assets and my own server tooling.'),
]
STACK = [('mobile', ['*Kotlin', '*React Native', 'Android', 'WatermelonDB']),  # * marks a daily driver
         ('web', ['*Next.js', '*TypeScript', 'React']),
         ('backend', ['*Spring Boot', '*FastAPI', 'Node.js', 'gRPC']),
         ('data', ['*PostgreSQL', 'MySQL', 'Redis', 'RabbitMQ', 'Firebase']),
         ('infra', ['*AWS', 'Oracle Cloud', 'Docker', 'NGINX', 'Proxmox', 'Cloudflare']),
         ('tools', ['Git', 'Postman', 'PostHog'])]

BASE_CSS = (".d{font-family:'Bricolage',system-ui,-apple-system,'Segoe UI',sans-serif}"
            ".m{font-family:'Geist Mono',ui-monospace,SFMono-Regular,Menlo,monospace}"
            ".in{animation:in .7s cubic-bezier(.2,.8,.2,1) both}@keyframes in{from{opacity:0;transform:translateY(10px)}}")
REDUCED = '@media (prefers-reduced-motion:reduce){*{animation:none!important}}'


# ---------- drawing helpers ----------

def n(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def delay(s):
    return f'animation-delay:{s:.2f}s'


def t(x, y, content, size, fam='d', fill=INK, wght=400, anchor='', cls='', style='', ls=None):
    """A <text>. `content` is markup: escape plain strings with escape() first."""
    a = f' text-anchor="{anchor}"' if anchor else ''
    a += f' letter-spacing="{ls}"' if ls is not None else ''
    a += f' style="{style}"' if style else ''
    return (f'<text x="{n(x)}" y="{n(y)}" class="{fam}{" " + cls if cls else ""}" font-size="{size}" '
            f'font-weight="{wght}" fill="{fill}"{a}>{content}</text>')


@functools.cache
def _metrics(fam, wght, opsz):
    axes = {'wght': wght} | ({'opsz': opsz} if opsz else {})
    f = instancer.instantiateVariableFont(TTFont(FONTS[fam][1]), axes)
    return f.getBestCmap(), f['hmtx'].metrics, f['head'].unitsPerEm


def width(s, size, fam='d', wght=400):
    # Bricolage has an optical-size axis, and browsers set it to the font size
    cmap, adv, upm = _metrics(fam, wght, min(96, max(12, size)) if fam == 'd' else None)
    return sum(adv[cmap[ord(c)]][0] if ord(c) in cmap else upm / 2 for c in s) * size / upm


def wrap(s, size, maxw, fam='d', wght=400):
    lines, cur = [], ''
    for word in s.split():
        nxt = f'{cur} {word}'.strip()
        if cur and width(nxt, size, fam, wght) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = nxt
    return lines + [cur]


def card(h, w=W):
    return (f'<defs><pattern id="rule" width="{w}" height="32" patternUnits="userSpaceOnUse">'
            f'<path d="M0 31.5H{w}" stroke="{RULE}"/></pattern></defs>'
            f'<rect width="{w}" height="{h}" rx="20" fill="{BG}"/><rect width="{w}" height="{h}" rx="20" fill="url(#rule)"/>'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="19.5" fill="none" stroke="{EDGE}"/>')


def title(text, y=72):
    return t(X0, y, escape(text), 30, 'd', INK, 800, cls='in', ls=-0.6)


# ---------- fonts and files ----------

TEXT = re.compile(r'<text[^>]*?class="([dm])\b[^"]*"[^>]*>(.*?)</text>', re.S)
TSPAN = re.compile(r'<tspan([^>]*)>(.*?)</tspan>', re.S)


def glyphs(body):
    """The characters each font has to draw, tspans with their own class counted for their own font."""
    used = {fam: set() for fam in FONTS}
    for fam, inner in TEXT.findall(body):
        def own(m):
            c = re.search(r'class="([dm])\b', m.group(1))
            used[c.group(1) if c else fam].update(unescape(m.group(2)))
            return ''
        used[fam].update(unescape(re.sub(r'<[^>]+>', '', TSPAN.sub(own, inner))))
    return used


def face(fam, chars):
    name, path = FONTS[fam]
    f = TTFont(path)
    cmap = f.getBestCmap()
    missing = sorted(c for c in chars if not c.isspace() and ord(c) not in cmap)
    if missing:
        raise SystemExit(f'{name} has no glyph for {missing}')
    opts = subset.Options(layout_features=['kern'])
    opts.drop_tables += ['meta']  # font metadata the browser never reads
    s = subset.Subsetter(opts)
    s.populate(text=''.join(sorted(chars)) + ALWAYS)
    s.subset(f)
    f.flavor = 'woff2'
    b = BytesIO()
    f.save(b)
    return (f"@font-face{{font-family:'{name}';src:url(data:font/woff2;base64,{b64encode(b.getvalue()).decode()}) "
            f"format('woff2');font-weight:100 900}}")


def write(name, h, label, body, css='', w=W):
    faces = ''.join(face(fam, chars) for fam, chars in glyphs(body).items() if chars)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
           f'aria-label="{escape(label, {chr(34): "&quot;"})}"><title>{escape(label)}</title>'
           f'<style>{faces}{BASE_CSS}{css}{REDUCED}</style>{body}</svg>\n')
    with open(f'img/{name}.svg', 'w') as f:
        f.write(svg)
    print(f'img/{name}.svg', f'{len(svg) / 1024:.0f} KB')


# ---------- live data ----------

def contributions():
    token = os.environ.get('GH_TOKEN') or subprocess.run(['gh', 'auth', 'token'], capture_output=True, text=True).stdout.strip()
    q = ('query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{'
         'weeks{contributionDays{date contributionCount}}}}}}')
    req = urllib.request.Request('https://api.github.com/graphql',
                                 json.dumps({'query': q, 'variables': {'login': LOGIN}}).encode(),
                                 {'Authorization': f'bearer {token}', 'User-Agent': 'profile-cards'})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get('errors'):
        raise SystemExit(f'GitHub API: {data["errors"]}')
    cal = data['data']['user']['contributionsCollection']['contributionCalendar']
    return [[(dt.date.fromisoformat(d['date']), d['contributionCount']) for d in w['contributionDays']] for w in cal['weeks']]


# ---------- cards ----------

def hero():
    body = [t(X0, 70, escape("hi, I'm"), 16, 'm', MUTED, cls='in')]
    body.append(t(X0, 146, 'Abhisek', 78, 'd', INK, 800, cls='in', style=delay(.08), ls=-2.6))
    body.append(t(X0, 218, f'Adhikari<tspan fill="{MINT}">.</tspan>', 78, 'd', INK, 800, cls='in', style=delay(.14), ls=-2.6))
    lines = wrap('Full-stack engineer and tech lead at SpacedRevision, building software that helps students '
                 'remember what they learn.', 20, 480)
    y = 262
    for i, line in enumerate(lines):
        line = escape(line).replace('SpacedRevision', f'<tspan fill="{MINT}" font-weight="600">SpacedRevision</tspan>')
        body.append(t(X0, y + i * 30, line, 20, 'd', SUB, cls='in', style=delay(.22 + i * .05)))
    h = max(330, y + (len(lines) - 1) * 30 + 44)

    # the forgetting curve: memory fades fast without review, and slower after every spaced review
    px0, py0, px1, py1 = 590, 40, X1, h - 40
    ax0, ax1, top, bot = px0 + 28, px1 - 24, py0 + 82, py1 - 44
    days, reviews, stability = 24, [1, 3, 7, 15], [1.8, 4, 9, 20, 45]
    X = lambda day: ax0 + (ax1 - ax0) * day / days
    Y = lambda r: bot - (bot - top) * r
    pts, start = [], 0
    for seg, end in enumerate(reviews + [days]):
        steps = max(4, int((end - start) * 3))
        pts += [(X(start + (end - start) * k / steps), Y(exp(-(end - start) * k / steps / stability[seg]))) for k in range(steps + 1)]
        start = end
    curve = 'M' + ' L'.join(f'{n(x)} {n(y)}' for x, y in pts)
    alone = 'M' + ' L'.join(f'{n(X(d / 4))} {n(Y(.15 + .85 * exp(-d / 4 / 1.8)))}' for d in range(days * 4 + 1))
    p = [f'<g class="in" style="{delay(.2)}"><rect x="{px0}" y="{py0}" width="{px1 - px0}" height="{py1 - py0}" rx="16" fill="{TILE}" stroke="{TILE_EDGE}"/>',
         f'<line x1="{ax0}" y1="{n(top)}" x2="{ax1}" y2="{n(top)}" stroke="{EDGE}" stroke-dasharray="3 5"/>',
         f'<line x1="{ax0}" y1="{n(bot)}" x2="{ax1}" y2="{n(bot)}" stroke="{EDGE}"/>',
         t(ax0, bot + 26, 'today', 13, 'm', MUTED), t(ax1, bot + 26, '3 weeks', 13, 'm', MUTED, anchor='end'),
         f'<line x1="{px0 + 24}" y1="{py0 + 30}" x2="{px0 + 44}" y2="{py0 + 30}" stroke="{MINT}" stroke-width="3"/>',
         t(px0 + 52, py0 + 35, 'memory, reviewed', 14, 'm', SUB),
         f'<line x1="{px0 + 206}" y1="{py0 + 30}" x2="{px0 + 226}" y2="{py0 + 30}" stroke="{MUTED}" stroke-width="2" stroke-dasharray="3 3"/>',
         t(px0 + 234, py0 + 35, 'not', 14, 'm', SUB), '</g>',
         f'<path d="{alone}" fill="none" stroke="{MUTED}" stroke-width="2" stroke-dasharray="3 4" class="fd"/>',
         f'<path d="{curve}" fill="none" stroke="{MINT}" stroke-width="3" stroke-linejoin="round" class="dr" pathLength="1" style="{delay(.7)}"/>']
    for r in reviews:
        at = .7 + 1.6 * r / days
        p.append(f'<g class="pop" style="{delay(at)}"><circle cx="{n(X(r))}" cy="{n(top)}" r="5.5" fill="{CORAL}"/></g>'
                 + t(X(r), top - 14, f'{r}d', 13, 'm', CORAL, 600, 'middle', 'in', delay(at)))
    label = ("Hi, I'm Abhisek Adhikari: full-stack engineer and tech lead at SpacedRevision, building software that helps "
             'students remember what they learn. Beside it, a forgetting curve: memory fades fast without review, and more '
             'slowly after each spaced review on days 1, 3, 7 and 15.')
    css = ('.dr{stroke-dasharray:1;animation:dr 1.6s cubic-bezier(.45,0,.2,1) both}@keyframes dr{from{stroke-dashoffset:1}}'
           '.pop{transform-box:fill-box;transform-origin:center;animation:pop .45s cubic-bezier(.34,1.56,.64,1) both}'
           '@keyframes pop{from{opacity:0;transform:scale(.2)}}')
    css += '.fd{animation:fd 1s ease .5s both}@keyframes fd{from{opacity:0}}'  # the dotted curve fades in, it can't be drawn
    write('hero', h, label, card(h) + ''.join(body) + ''.join(p), css)


def buttons():
    for key, label, hot in BUTTONS:
        size, arrow = 17, ' ↗'
        bw = round(width(label + arrow, size, 'm', 600) + 44)
        fg, bg, bd, ar = (ON_MINT, MINT, MINT, ON_MINT) if hot else (INK, TILE, TILE_EDGE, MUTED)
        body = (f'<rect x="1" y="1" width="{bw - 2}" height="44" rx="12" fill="{bg}" stroke="{bd}"/>'
                + t(22, 29, f'{escape(label)}<tspan fill="{ar}">{arrow}</tspan>', size, 'm', fg, 600))
        write(f'btn-{key}', 46, label, body, w=bw)


def stats(weeks):
    days = [d for w in weeks for d in w]
    today = days[-1][0]
    total = sum(c for _, c in days)
    active = sum(1 for _, c in days if c)
    streak = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        streak = max(streak, run)
    best_day, best_n = max(days, key=lambda d: d[1])
    tiles = [(f'{total:,}', 'contributions', f'in the last {len(days)} days'),
             (f'{active}', 'days with activity', f'{active / len(days):.0%} of the year'),
             (f'{streak}', 'day streak,', 'my longest this year'),
             (f'{best_n}', 'on my busiest day,', f'{best_day.day} {best_day:%b %Y}')]
    tw, gap, y0, th = (X1 - X0 - 48) / 4, 16, 104, 136
    body = [card(280), title('The last year on GitHub'),
            t(X1, 70, escape(f'redrawn nightly · {today.day} {today:%b %Y}'), 14, 'm', MUTED, anchor='end', cls='in')]
    for i, (big, l1, l2) in enumerate(tiles):
        x, hot = X0 + i * (tw + gap), i == 0
        fg, sub, bg, bd = (ON_MINT, '#1d5a46', MINT, MINT) if hot else (INK, SUB, TILE, TILE_EDGE)
        body.append(f'<g class="in" style="{delay(.1 + i * .08)}"><rect x="{n(x)}" y="{y0}" width="{n(tw)}" height="{th}" rx="16" fill="{bg}" stroke="{bd}"/>'
                    + t(x + 20, y0 + 66, big, 52, 'd', fg, 800, ls=-2)
                    + t(x + 20, y0 + 96, escape(l1), 14, 'm', sub) + t(x + 20, y0 + 116, escape(l2), 14, 'm', sub) + '</g>')
    label = (f'The last year on GitHub: {total:,} contributions, {active} days with activity, a longest streak of {streak} '
             f'days, and {best_n} contributions on the busiest day, {best_day.day} {best_day:%B %Y}.')
    write('stats', 280, label, ''.join(body))


def year(weeks):
    days = [d for w in weeks for d in w]
    today = days[-1][0]
    pitch = (X1 - X0 + 3) / len(weeks)
    cell, y0 = pitch - 3, 104
    nonzero = sorted(c for _, c in days if c)
    cuts = [nonzero[int(len(nonzero) * f)] for f in (.25, .5, .75)] if nonzero else [1, 2, 3]
    shade = lambda c: HEAT[0] if not c else HEAT[1 + sum(c > k for k in cuts)]

    cols = []
    for ci, w in enumerate(weeks):
        x = X0 + ci * pitch
        rects = ''.join(f'<rect x="{n(x)}" y="{n(y0 + ((d.weekday() + 1) % 7) * pitch)}" width="{n(cell)}" height="{n(cell)}" '
                        f'rx="3.5" fill="{shade(c)}"/>' for d, c in w)
        cols.append(f'<g class="in" style="{delay(ci * .012)}">{rects}</g>')

    # one bar per whole month under its columns (a month cut off at the start of the range is left out)
    span = {}
    for ci, w in enumerate(weeks):
        for d, c in w:
            k = (d.year, d.month)
            cols_sum, count, total, first = span.get(k, (0, 0, 0, d))
            span[k] = (cols_sum + ci, count + 1, total + c, min(first, d))
    months = [k for k, v in span.items() if v[3].day == 1]
    now = (today.year, today.month)
    full = [k for k in months if k != now] or months
    best = max(full, key=lambda k: span[k][2])
    top = max(span[k][2] for k in months) or 1
    base, tall, bars = 340, 70, []
    for i, k in enumerate(months):
        cols_sum, count, total, _ = span[k]
        cx = X0 + (cols_sum / count + .5) * pitch - 1.5
        bh = max(3, tall * total / top)
        style = f'fill="{MINT}"' if k == best else (f'fill="none" stroke="{MINT}" stroke-dasharray="3 3"' if k == now else f'fill="{HEAT[2]}"')
        bars.append(f'<rect x="{n(cx - 18)}" y="{n(base - bh)}" width="36" height="{n(bh)}" rx="5" {style} class="bar" style="{delay(.3 + i * .05)}"/>'
                    + t(cx, base - bh - 8, f'{total:,}', 13, 'm', MINT if k == best else SUB, 600, 'middle', 'in', delay(.5 + i * .05))
                    + t(cx, base + 24, f'{dt.date(k[0], k[1], 1):%b}', 13, 'm', MUTED, anchor='middle'))
    legend = ''.join(f'<rect x="{n(X1 - 146 + i * 20)}" y="57" width="14" height="14" rx="3" fill="{c}"/>' for i, c in enumerate(HEAT))
    h = base + 84
    body = [card(h), title('Every day of the last year'),
            t(X1 - 154, 69, 'less', 13, 'm', MUTED, anchor='end'), legend, t(X1, 69, 'more', 13, 'm', MUTED, anchor='end'),
            ''.join(cols), f'<line x1="{X0}" y1="{base + .5}" x2="{X1}" y2="{base + .5}" stroke="{EDGE}"/>', ''.join(bars),
            t(X0, h - 26, escape(f'contributions per day, with a bar for each month · dashed: {today:%B} so far'), 13, 'm', MUTED)]
    label = (f'Contributions per day over the last year, with monthly totals. The busiest month was '
             f'{dt.date(best[0], best[1], 1):%B %Y} with {span[best][2]:,}.')
    css = ('.bar{transform-box:fill-box;transform-origin:bottom;animation:gr .9s cubic-bezier(.2,.8,.2,1) both}'
           '@keyframes gr{from{transform:scaleY(0)}}')
    write('year', h, label, ''.join(body), css)


def building():
    body = [t(X0, 64, 'NOW BUILDING', 14, 'm', MINT, 600, cls='in', ls=2),
            t(X0, 116, 'SpacedRevision', 48, 'd', INK, 800, cls='in', style=delay(.06), ls=-1.4)]
    pill = 'spacedrevision.com ↗'
    pw = width(pill, 15, 'm', 500) + 32
    body.append(f'<g class="in" style="{delay(.1)}"><rect x="{n(X1 - pw)}" y="84" width="{n(pw)}" height="36" rx="18" fill="none" stroke="{MINT}"/>'
                + t(X1 - pw / 2, 107, escape(pill), 15, 'm', MINT, 500, 'middle') + '</g>')
    y = 158
    for line in wrap('A learning platform that helps students keep what they study: structured courses, flashcards '
                     'and MCQs on a spaced-repetition schedule, and a community to learn with.', 19, X1 - X0):
        body.append(t(X0, y, escape(line), 19, 'd', SUB, cls='in', style=delay(.14)))
        y += 28
    y += 6
    fw, fh = (X1 - X0 - 12) / 2, 50
    for i, f in enumerate(FEATURES):
        x, fy = X0 + (i % 2) * (fw + 12), y + (i // 2) * (fh + 10)
        body.append(f'<g class="in" style="{delay(.2 + i * .05)}"><rect x="{n(x)}" y="{n(fy)}" width="{n(fw)}" height="{fh}" rx="12" fill="{TILE}" stroke="{TILE_EDGE}"/>'
                    + t(x + 18, fy + 31, f'{i + 1:02}', 14, 'm', MINT, 600) + t(x + 56, fy + 32, escape(f), 18, 'd', INK, 500) + '</g>')
    y += 3 * (fh + 10) + 26
    stack = ('stack  React Native + Kotlin · Next.js · Spring Boot · FastAPI · PostgreSQL · RabbitMQ · '
             'PostHog (self-hosted) · Razorpay · AWS + Oracle Cloud')
    for i, line in enumerate(wrap(stack, 14, X1 - X0, 'm')):
        line = escape(line).replace('stack', f'<tspan fill="{MINT}">stack</tspan>', 1 if i == 0 else 0)
        body.append(t(X0, y, line, 14, 'm', MUTED))
        y += 22
    h = round(y + 20)
    label = ('Now building SpacedRevision, a learning platform that helps students keep what they study: '
             + ', '.join(FEATURES).lower() + '. ' + stack.replace('stack  ', 'Stack: ') + '.')
    write('building', h, label, card(h) + ''.join(body))


def pipeline():
    cy, ly, h = 254, 416, 474

    def box(x, y, w, label, h=46, color=INK, edge=TILE_EDGE):
        return (f'<rect x="{x}" y="{y - h / 2}" width="{w}" height="{h}" rx="10" fill="{TILE}" stroke="{edge}"/>'
                + t(x + w / 2, y + 5, escape(label), 15, 'm', color, 500, 'middle'))

    def flow(d, color, tip, way):
        x, y = tip
        head = {'r': f'M{x} {y}l-9 -5.5v11z', 'l': f'M{x} {y}l9 -5.5v11z', 'd': f'M{x} {y}l-5.5 -9h11z'}[way]
        return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2" class="fl"/><path d="{head}" fill="{color}"/>'

    nodes = [(48, 116, 'raw video'), (200, 72, 'S3'), (308, 76, 'SQS'), (420, 104, 'poller')]
    body = [card(h), title('GPU video transcoding, self-hosted'),
            t(X0, 104, escape('A Proxmox box with an RTX 4060: one upload in, four resolutions out, progress streamed live.'), 18, 'd', SUB, cls='in', style=delay(.05))]
    parts = [box(x, cy, w, label) for x, w, label in nodes]
    for (x, w, _), (nx, _, _) in zip(nodes, nodes[1:]):
        parts.append(flow(f'M{x + w + 4} {cy}H{nx - 6}', MINT, (nx - 4, cy), 'r'))
    wx, ww, out = 590, 176, 820
    parts.append(f'<rect x="{wx - 12}" y="{cy - 104}" width="{ww + 24}" height="208" rx="14" fill="none" stroke="{EDGE}" stroke-dasharray="4 5"/>')
    parts.append(t(wx + ww / 2, cy - 114, escape('ffmpeg × 4 in Docker'), 13, 'm', MUTED, anchor='middle'))
    for i, (res, secs) in enumerate([('1080p', 2.8), ('720p', 2.1), ('480p', 1.6), ('240p', 1.1)]):
        wy = cy + (i - 1.5) * 46
        parts.append(f'<rect x="{wx}" y="{wy - 19}" width="{ww}" height="38" rx="9" fill="{TILE}" stroke="{TILE_EDGE}"/>'
                     + t(wx + 16, wy + 5, res, 15, 'm', INK, 500)
                     + f'<rect x="{wx + 78}" y="{wy - 3}" width="82" height="6" rx="3" fill="{EDGE}"/>'
                     + f'<rect x="{wx + 78}" y="{wy - 3}" width="82" height="6" rx="3" fill="{MINT}" class="pb" style="animation-duration:{secs}s"/>')
        parts.append(flow(f'M528 {cy}C559 {cy} 559 {n(wy)} {wx - 6} {n(wy)}', MINT, (wx - 4, n(wy)), 'r'))
        parts.append(flow(f'M{wx + ww + 4} {n(wy)}C{wx + ww + 28} {n(wy)} {wx + ww + 28} {cy} {out - 6} {cy}', MINT, (out - 4, cy), 'r'))
    parts.append(box(out, cy, 72, 'S3'))
    # live logs go back to the person who uploaded
    parts.append(flow(f'M{wx + ww / 2} {cy + 108}V{ly - 28}', CORAL, (wx + ww / 2, ly - 23), 'd'))
    parts.append(t(wx + ww / 2 + 12, cy + 128, 'live logs', 13, 'm', CORAL))
    parts.append(box(wx, ly, ww, 'pub/sub', edge='#4a2c28'))
    parts.append(box(380, ly, 156, 'socket server', edge='#4a2c28'))
    parts.append(box(236, ly, 96, 'user', edge='#4a2c28'))
    parts.append(flow(f'M{wx - 4} {ly}H{536 + 6}', CORAL, (536 + 4, ly), 'l'))
    parts.append(flow(f'M376 {ly}H{332 + 6}', CORAL, (332 + 4, ly), 'l'))
    body.append(f'<g class="in" style="{delay(.12)}">' + ''.join(parts) + '</g>')
    label = ('GPU video transcoding, self-hosted on Proxmox with an RTX 4060. A raw video goes to S3, an S3 event goes to SQS, '
             'a poller starts four ffmpeg containers in parallel for 1080p, 720p, 480p and 240p, and the renditions go back to S3. '
             'Live logs flow through pub/sub to a socket server and on to the user.')
    css = ('.fl{stroke-dasharray:6 7;animation:fl .8s linear infinite}@keyframes fl{to{stroke-dashoffset:-13}}'
           '.pb{transform-box:fill-box;transform-origin:left;animation:pb 2s cubic-bezier(.4,0,.6,1) infinite}'
           '@keyframes pb{0%{transform:scaleX(0)}80%,100%{transform:scaleX(1)}}')
    write('pipeline', h, label, ''.join(body), css)


def highlights():
    tw, gap, y0 = (X1 - X0 - 16) / 2, 16, 100
    wrapped = [wrap(body, 17, tw - 48) for _, _, body in HIGHLIGHTS]
    rows = [max(len(wrapped[i]), len(wrapped[i + 1])) for i in (0, 2)]
    th = [104 + r * 25 for r in rows]
    out = [title('Under the hood')]
    for i, (kicker, head, _) in enumerate(HIGHLIGHTS):
        x, y = X0 + (i % 2) * (tw + gap), y0 + (0 if i < 2 else th[0] + gap)
        lines = ''.join(t(x + 24, y + 98 + j * 25, escape(line), 17, 'd', SUB) for j, line in enumerate(wrapped[i]))
        out.append(f'<g class="in" style="{delay(.1 + i * .08)}"><rect x="{n(x)}" y="{n(y)}" width="{n(tw)}" height="{th[i // 2]}" rx="16" fill="{TILE}" stroke="{TILE_EDGE}"/>'
                   + t(x + 24, y + 36, kicker, 13, 'm', MINT, 600, ls=1.6)
                   + t(x + 24, y + 68, escape(head), 23, 'd', INK, 700, ls=-0.4) + lines + '</g>')
    h = round(y0 + th[0] + gap + th[1] + 40)
    label = 'Under the hood: ' + ' '.join(f'{head}: {body}' for _, head, body in HIGHLIGHTS)
    write('highlights', h, label, card(h) + ''.join(out))


def stack():
    out, y = [title('Stack'), f'<circle cx="{n(X1 - width("daily drivers", 13, "m") - 12)}" cy="64.5" r="5" fill="{MINT}"/>',
              t(X1, 69, 'daily drivers', 13, 'm', MUTED, anchor='end')], 100
    for r, (group, items) in enumerate(STACK):
        x = 176
        row = [t(X0, y + 23, group, 14, 'm', MUTED)]
        for item in items:
            main, name = item.startswith('*'), item.lstrip('*')
            cw = width(name, 15, 'm', 500) + 32
            row.append(f'<rect x="{n(x)}" y="{y}" width="{n(cw)}" height="34" rx="17" fill="{TILE}" stroke="{MINT if main else TILE_EDGE}"/>'
                       + t(x + cw / 2, y + 22, escape(name), 15, 'm', INK, 500, 'middle'))
            x += cw + 10
        out.append(f'<g class="in" style="{delay(.08 + r * .06)}">' + ''.join(row) + '</g>')
        y += 48
    h = y + 26
    label = 'Stack. ' + '. '.join(f'{g}: ' + ', '.join(i.lstrip('*') for i in items) for g, items in STACK) + '.'
    write('stack', h, label, card(h) + ''.join(out))


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    weeks = contributions()  # first, so a failed API call leaves every card as it was
    os.makedirs('img', exist_ok=True)
    hero()
    buttons()
    stats(weeks)
    year(weeks)
    building()
    pipeline()
    highlights()
    stack()


if __name__ == '__main__':
    main()
