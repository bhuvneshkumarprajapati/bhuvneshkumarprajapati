"""Refresh the two animated profile cards from public GitHub activity."""
from collections import Counter
from html import escape
import json
from datetime import date
from pathlib import Path
from subprocess import check_output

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


QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions totalIssueContributions totalPullRequestContributions
      totalRepositoriesWithContributedCommits
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
    repositories(first: 60, after: $after, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        languages(first: 30, orderBy: {field: SIZE, direction: DESC}) {
          totalSize
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def github():
    """Use the public profile data visible to the workflow's standard token."""
    args = ['gh', 'api', 'graphql', '-f', 'query=' + QUERY, '-f', 'login=' + USER]
    repos = []
    while True:
        data = json.loads(check_output(args, timeout=60))['data']['user']
        page = data['repositories']
        repos.extend(page['nodes'])
        if not page['pageInfo']['hasNextPage']:
            return data['contributionsCollection'], repos
        args = args[:7] + ['-f', 'after=' + page['pageInfo']['endCursor']]


def streaks(days):
    active, current, best = 0, [], []
    for i, day in enumerate(days):
        if day['contributionCount']:
            current.append(day['date'])
            active += 1
            if len(current) > len(best):
                best = current.copy()
        elif i < len(days) - 1:  # Today is still in progress.
            current = []
    return active, current, best


def span(run):
    if not run:
        return 'No active days'
    fmt = '%b %d, %Y' if run[0][:4] != run[-1][:4] else '%b %d'
    return ' – '.join(date.fromisoformat(d).strftime(fmt) for d in dict.fromkeys([run[0], run[-1]]))


def label(x, y, value, size=17, color='#dce4ef', anchor='start', weight=500):
    return (f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" '
            f'text-anchor="{anchor}" font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')


def stats(activity, repos, days):
    green, cyan, pink = '#28ff71', '#27efff', '#ff32d7'
    active, current, best = streaks(days)
    body = ['''<style>
@media (prefers-reduced-motion:no-preference){
 @keyframes fill {from{stroke-dashoffset:100}to{stroke-dashoffset:0}}
 @keyframes slide {from{transform:scaleX(0)}to{transform:scaleX(1)}}
 @keyframes fire {50%{transform:translateY(-4px)}}
 .ring{animation:fill 1.4s ease-out}
 .langs{transform-origin:584px 78px;animation:slide 1.4s ease-out}
 .flame{animation:fire 1.9s ease-in-out infinite}
}
</style>
<rect x="1" y="1" width="552" height="230" rx="8" fill="#0d1117" stroke="#9caac0"/>
<rect x="561" y="1" width="438" height="230" rx="8" fill="#0d1117" stroke="#9caac0"/>
<rect x="178" y="245" width="644" height="238" rx="9" fill="#0d1117" stroke="#28ff71"/>
<path d="M393 277V452M607 277V452" stroke="#209655"/>
<clipPath id="bar"><rect x="584" y="67" width="392" height="11" rx="5"/></clipPath>''',
            label(28, 40, 'My GitHub Statistics', 22, green, weight=700),
            label(584, 40, 'My Programming Languages', 22, green, weight=700)]
    metrics = [
        ('Stars received', sum(r['stargazerCount'] for r in repos), 'M9 1l2.5 5.3L17 7l-4 4 .9 5.5L9 14l-5 2.5L5 11 1 7l5.5-.7Z'),
        ('Commits', activity['totalCommitContributions'], 'M1 8a8 8 0 1 1 2 6M1 3v5h5M9 4v5l3 2'),
        ('Pull requests', activity['totalPullRequestContributions'], 'M3 5v8M15 13V7q0-4-4-4H9l3-2M9 3l3 3M3 1a2 2 0 1 0 .1 0M3 13a2 2 0 1 0 .1 0M15 13a2 2 0 1 0 .1 0'),
        ('Issues opened', activity['totalIssueContributions'], 'M9 1a8 8 0 1 0 .1 0M9 5v5M9 13v.3'),
        ('Repos with commits', activity['totalRepositoriesWithContributedCommits'], 'M3 15V3q0-2 2-2h10v13H5q-4 0-1 3h11M7 4v6')]
    for i, (title, number, icon) in enumerate(metrics):
        y = 76 + i * 29
        body.extend([f'<path transform="translate(28 {y-15})" stroke="{cyan}" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" fill="none" d="{icon}"/>',
                     label(59, y, title, 17, weight=600), label(270, y, number, 18, weight=700)])
    body.extend(['<circle cx="435" cy="122" r="54" stroke="#124730" fill="none" stroke-width="7"/>',
                 f'<circle class="ring" cx="435" cy="122" r="54" stroke="{green}" fill="none" stroke-width="7" stroke-linecap="round" pathLength="100" stroke-dasharray="{100*active/len(days):.2f} 100" transform="rotate(-90 435 122)"/>',
                 label(435, 124, active, 32, '#effaff', 'middle', 700),
                 label(435, 144, 'active days', 14, '#b4c3d7', 'middle')])

    sizes, colors, total = Counter(), {}, 0
    for repo in repos:
        total += repo['languages']['totalSize']
        for edge in repo['languages']['edges']:
            name = edge['node']['name']
            colors[name] = edge['node']['color'] or '#8999ad'
            sizes[name] += edge['size']
    top = sizes.most_common(8)
    if sum(size for _, size in top) < total:
        top = top[:7]
        top.append(('Other', total - sum(size for _, size in top)))
        colors['Other'] = '#8999ad'
    body.append('<g clip-path="url(#bar)"><g class="langs">')
    cursor = 584
    for name, size in top:
        w = 392 * size / total
        body.append(box(round(cursor, 2), 67, round(w, 2), 11, colors[name], 0))
        cursor += w
    body.append('</g></g>')
    for i, (name, size) in enumerate(top):
        x, y = 590 + i % 2 * 201, 110 + i // 2 * 30
        pct = f'{size/total:.2%}'
        title = f'{name} ({pct})'
        body.extend([f'<circle cx="{x}" cy="{y-5}" r="6" fill="{colors[name]}"/>',
                     label(x+13, y, title, min(15, round(309/len(title), 1)))])
    if not top:
        body.append(label(584, 120, 'No language data available'))
    body.extend(['''<circle cx="500" cy="340" r="53" fill="none" stroke="#ff32d7" stroke-width="6"/>
<circle cx="500" cy="287" r="20" fill="#0d1117"/>
<path class="flame" fill="#ff32d7" fill-rule="evenodd" d="M498 262C503 276 487 276 488 289A13 13 0 0 0 514 287Q514 278 508 273Q509 280 504 281Q508 271 498 262ZM500 283Q487 295 501 296Q510 295 506 286Q504 291 500 291Z"/>'''])
    figures = [(285, activity['contributionCalendar']['totalContributions'], 'Contributions', span([days[0]['date'],days[-1]['date']])),
               (500, len(current), 'Current streak', span(current)),
               (714, len(best), 'Longest streak', span(best))]
    for x, count, title, dates in figures:
        center = x == 500
        body.extend([label(x, 353, count, 36, green if center else cyan, 'middle', 700),
                     label(x, 421 if center else 404, title, 18, cyan if center else '#dce4ef', 'middle', 700 if center else 500),
                     label(x, 452 if center else 439, dates, 13, '#a7b4c6', 'middle')])
    card('stats', 486, body)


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
    activity, repos = github()
    days = [day for week in activity['contributionCalendar']['weeks'] for day in week['contributionDays']]
    levels = ['NONE', 'FIRST_QUARTILE', 'SECOND_QUARTILE', 'THIRD_QUARTILE', 'FOURTH_QUARTILE']
    snake([(day['date'], levels.index(day['contributionLevel'])) for day in days])
    stats(activity, repos, days)
