"""Refresh the two animated profile cards from public GitHub activity."""
from collections import Counter
from html import escape
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen

USER = 'bhuvneshkumarprajapati'
GREEN, CYAN = '#47ffa5', '#54edff'


def card(name, height, body):
    content = '\n'.join(body)
    Path(f'assets/{name}.svg').write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1000" height="{height}" viewBox="0 0 1000 {height}">
<g font-family="monospace" fill="#edf5ff" text-anchor="middle">
{content}
</g>
</svg>
''')


def text(x, y, value, color='#eef4ff', size=18):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="bold">{escape(str(value))}</text>')


def box(x, y, w, h, color, r=10):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>'


def public_repos():
    token = os.getenv('GH_TOKEN')
    headers = {'Authorization': f'Bearer {token}'} if token else {}
    page = 1
    while True:
        url = f'https://api.github.com/users/{USER}/repos?per_page=100&page={page}'
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            data = json.load(response)
        yield from (r for r in data if not r['fork'] and not r['private'])
        if len(data) < 100:
            return
        page += 1


def stats(repos):
    langs = Counter(r['language'] for r in repos if r['language'])
    body = ['''<style>
@media (prefers-reduced-motion:no-preference) {
  @keyframes grow {from{transform:scaleX(0)}to{transform:scaleX(1)}}
  .bar {transform-origin:680px 0; animation:grow 1.2s ease-out both}
  @keyframes pulse {from{stroke-dashoffset:520}to{stroke-dashoffset:0}}
  .pulse {animation:pulse 5s linear infinite}
}
</style>''', box(0, 0, 480, 190, '#0d1117'), box(490, 0, 510, 190, '#0d1117'),
            text(240, 43, 'PUBLIC REPOS  /  EXCL. FORKS', GREEN),
            text(745, 43, 'PRIMARY LANGUAGE BY REPO', GREEN),
            '<path d="M30 172H450" stroke="#233144" stroke-width="3"/>',
            '<path class="pulse" d="M30 172H450" stroke="#51edff" stroke-width="3" stroke-dasharray="56 464"/>']
    counts = [('Repos', len(repos)), ('Stars', sum(r['stargazers_count'] for r in repos)),
              ('Languages', len(langs))]
    for i, (name, n) in enumerate(counts):
        x = 80 + i * 160
        body.extend([text(x, 114, n, CYAN, 40), text(x, 151, name)])
    for i, (name, n) in enumerate(langs.most_common(3)):
        y = 84 + i * 38
        share = n / sum(langs.values())
        color = ['#ffce59', CYAN, '#f468db'][i]
        bar = box(680, y - 14, round(230 * share, 2), 14, color)
        body.extend([text(590, y, name, size=min(15, 250 / len(name))),
                     box(680, y - 14, 230, 14, '#253046'),
                     f'<g class="bar" style="animation-delay:{i * 150}ms">{bar}</g>',
                     text(950, y, f'{share:.0%}', size=15)])
    card('stats', 190, body)


def snake(days):
    if len(days) < 340:
        raise ValueError('Incomplete GitHub contribution calendar')
    body = ['<style>@media (prefers-reduced-motion:reduce){.snake{display:none}}</style>',
            box(0, 0, 1000, 216, '#0e1726'), text(156, 38, 'CONTRIBUTION ACTIVITY', CYAN),
            text(810, 38, f'{days[0][0]} / {days[-1][0]}', size=15)]
    colors = ['#202e40', '#174669', '#167caa', '#19bbc9', GREEN]
    active = {}
    for i, (_, level) in enumerate(days):
        col, row = divmod(i, 7)
        x, y = 25 + 18 * col, 65 + 18 * row
        body.append(box(x, y, 14, 14, colors[int(level)], 3))
        if int(level):
            active.setdefault(x, []).append(y)

    # Visit active days in each column, then return along the bottom edge.
    if active:
        x, y = 25, 65
        route = f'M{x} {y}'
        distance = 0
        for column, rows in active.items():
            route += f'H{column}'
            distance += column - x
            x = column
            if abs(rows[-1] - y) < abs(rows[0] - y):
                rows.reverse()
            for row in rows:
                if row != y:
                    route += f'V{row}'
                    distance += abs(row - y)
                    y = row
        route += 'V191H25Z'
        distance += 191 - y + x - 25 + 191 - 65
        # Pace tail segments one cell apart even as the calendar changes.
        speed = 114
        body.append(f'<defs><path id="route" d="{route}"/></defs><g class="snake">')
        tail = ['#fff', '#ff60da', '#ec32c4', '#db24b3', '#b623a2', '#902284', '#69246a']
        for i in reversed(range(len(tail))):
            start = ((distance * .28 - i * 18) % distance) / speed
            body.append(f'<g transform="translate(7 7)"><g><animateMotion dur="{distance/speed:.3f}s" begin="-{start:.3f}s" '
                        'repeatCount="indefinite" rotate="auto"><mpath xlink:href="#route"/></animateMotion>')
            body.append(box(-7, -7, 14, 14, tail[i], 4))
            if i == 0:
                body.append('<circle cx="3" cy="-3" r="1.6" fill="#182244"/>'
                            '<circle cx="3" cy="3" r="1.6" fill="#182244"/>')
            body.append('</g></g>')
        body.append('</g>')
    card('snake', 216, body)


if __name__ == '__main__':
    stats(list(public_repos()))
    with urlopen(f'https://github.com/users/{USER}/contributions', timeout=30) as response:
        html = response.read().decode()
    snake(sorted(re.findall(r'data-date="([0-9-]+)"[^>]*data-level="(\d)"', html)))
