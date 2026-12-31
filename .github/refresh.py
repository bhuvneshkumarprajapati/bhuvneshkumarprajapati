from pathlib import Path
from urllib.request import urlopen,Request
import json,re,os,collections
user='bhuvneshkumarprajapati'
def svg(file,h,body):
    Path('assets/'+file+'.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{h}" viewBox="0 0 1000 {h}"><g font-family="monospace" fill="#edf5ff" text-anchor="middle">{body}</g></svg>')
def t(x,y,s,c='#eef4ff',size=18):
    return f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" font-weight="bold">{s}</text>'
def box(x,y,w,h,c,r=10):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>'
green='#47ffa5'
cyan='#54edff'
headers={'Authorization':'Bearer '+os.environ['GH_TOKEN']} if os.getenv('GH_TOKEN') else {}
repos=[]
page=1
while True:
    data=json.load(urlopen(Request(f'https://api.github.com/users/{user}/repos?per_page=100&page={page}',headers=headers)))
    repos.extend(r for r in data if not r['fork'] and not r['private'])
    if len(data)<100: break
    page+=1
langs=collections.Counter(r['language'] for r in repos if r['language'])
a=box(0,0,480,190,'#0d1117')+box(490,0,510,190,'#0d1117')+t(240,43,'PUBLIC REPOS  /  EXCL. FORKS',green)+t(745,43,'PRIMARY LANGUAGE BY REPO',green)
for i,(name,n) in enumerate([('Repos',len(repos)),('Stars',sum(r['stargazers_count'] for r in repos)),('Languages',len(langs))]):
    a+=t(80+i*160,114,n,cyan,40)+t(80+i*160,151,name)
for i,(name,n) in enumerate(langs.most_common(3)):
    y=84+i*38
    a+=t(595,y,name,size=15)+box(680,y-14,230,14,'#253046')+box(680,y-14,230*n/sum(langs.values()),14,['#ffce59',cyan,'#f468db'][i])+t(950,y,f'{n/sum(langs.values()):.0%}',size=15)
svg('stats',190,a)
html=urlopen(f'https://github.com/users/{user}/contributions').read().decode()
days=sorted(re.findall(r'data-date="([0-9-]+)"[^>]*data-level="(\d)"',html))
assert len(days)>340
a=box(0,0,1000,216,'#0e1726')+t(156,38,'CONTRIBUTION ACTIVITY',cyan)+t(810,38,days[0][0]+' / '+days[-1][0],size=15)
path=[]
for i,(date,v) in enumerate(days):
    col,row=divmod(i,7)
    x,y=25+18*col,65+18*row
    a+=box(x,y,14,14,['#202e40','#174669','#167caa','#19bbc9',green][int(v)],3)
    if int(v): path.append((x,y))
if path:
    d='M'+' L'.join(f'{x} {y}' for x,y in path+path[:1])
    for i in reversed(range(7)):
        a+=f'<rect width="14" height="14" rx="4" fill="{["#fff","#ff60da","#ec32c4","#db24b3","#b623a2","#902284","#69246a"][i]}"><animateMotion dur="26s" begin="-{1-i*.11}s" repeatCount="indefinite" path="{d}"/></rect>'
svg('snake',216,a)
