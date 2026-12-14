import json, os, random, urllib.request, re, math
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
user=os.getenv('BYTE_USER','')
if user:
    assert re.fullmatch('[A-Za-z0-9-]+',user)
    query='''query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{weekday contributionCount contributionLevel}}}}}}'''
    req=urllib.request.Request('https://api.github.com/graphql',json.dumps(dict(query=query,variables={'u':user})).encode(),{'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json'})
    data=json.load(urllib.request.urlopen(req,timeout=40))
    weeks=data['data']['user']['contributionsCollection']['contributionCalendar']['weeks'][-53:]
    levels='NONE FIRST_QUARTILE SECOND_QUARTILE THIRD_QUARTILE FOURTH_QUARTILE'.split()
    grid={(x,d['weekday']):(levels.index(d['contributionLevel']),d['contributionCount']) for x,w in enumerate(weeks,53-len(weeks)) for d in w['contributionDays']}
else:
    rng=random.Random(35)
    grid={}
    for x in range(53):
        p=.46+.28*math.sin(x*.56)
        for y in range(7):
            n=rng.randint(1,12) if rng.random()<p else 0
            grid[x,y]=((n+2)//3,n)
glyph=dict(zip('BYTERUSH0123456789',['E99E99E','9996222','F666666','F88E88F','E99EA99','9999996','788611E','999F999','6999996','2622227','691248F','E11611E','99F1111','F88E11E','688E996','F112444','6996996','6997116']))
glyph['T']='F444444'
glyph['4']='999F111'
def pixels(word,x,y,k,color):
    d=''
    for i,c in enumerate(word):
        if c==' ':continue
        for j,h in enumerate(glyph[c]):
            for b in range(4):
                if int(h,16)&(8>>b):d+=f'M{x+(5*i+b)*k} {y+j*k}h{k}v{k}h-{k}Z'
    return f'<path fill="{color}" d="{d}"/>'
s=['''<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="310" viewBox="0 0 1080 310" font-family="Consolas,monospace" font-weight="bold">
<title>Byte Rush</title><defs><pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><path stroke="#08031b" opacity=".13" d="M0 0H4"/></pattern></defs>
<rect width="1080" height="310" rx="20" fill="#20173e"/>
<rect x="7" y="7" width="1066" height="296" rx="15" stroke="#594887" stroke-width="2" fill="none"/>
<path fill="#100d28" stroke="#7861ba" stroke-width="3" d="M42 76H1038V82H1044V246H1038V252H42V246H36V82H42Z"/>''']
a=s.append
for i in range(3):
    a(f'<path transform="translate({42+i*14} 26)" fill="{["#7c52ee","#e95ad7","#ffce42"][i]}" d="M0 28L10 0H20L10 28Z"/>')
a(pixels('BYTE RUSH',103,30,4,'#ae3476')+pixels('BYTE RUSH',103,26,4,'#ffe05b'))
for i in range(3):
    a(f'<path transform="translate({310+31*i} 31) scale(3)" fill="#ff568e" d="M1 0H3V1H4V0H6V1H7V3H6V4H5V5H4V6H3V5H2V4H1V3H0V1H1Z"/>')
a('<text x="835" y="48" fill="#c1adee" letter-spacing="3" font-size="18">SCORE</text>')
colors=['#302854','#5f49b0','#9866fb','#ed67df','#61f4ee']
# Backbite moves randomize a full grid path without self intersections.
def fallback(grid):
    rng=random.Random(92)
    cells=[(x,y) for y in range(7) for x in (range(53) if y%2==0 else reversed(range(53)))]
    def near(a,b):
        return abs(a[0]-b[0])+abs(a[1]-b[1])==1
    def bend(a,b,c):
        return a[0]!=c[0] and a[1]!=c[1]
    best=None
    for trial in range(80):
        for _ in range(110):
            if rng.randrange(2):cells.reverse()
            x,y=cells[-1]
            q=rng.choice([(x+1,y),(x-1,y),(x,y+1),(x,y-1)])
            if 0<=q[0]<53 and 0<=q[1]<7 and q!=cells[-2]:
                k=cells.index(q)+1
                cells[k:]=cells[k:][::-1]
        active=lambda c:grid.get(c,(0,0))[0]
        targets=[i for i,c in enumerate(cells) if active(c)]
        if len(targets)<12:targets=[0,len(cells)-1]
        i=max(0,targets[0]-4)
        route=[]
        while i<=targets[-1]:
            route.append(cells[i])
            j=i+1
            while j<targets[-1] and not active(cells[j]) and len(targets)>2:j+=1
            i=next((k for k in range(j,i,-1) if k<len(cells) and near(cells[i],cells[k])),i+1)
        run=penalty=0
        for a,b,c in zip(route,route[1:],route[2:]):
            run=0 if bend(a,b,c) else run+1
            penalty+=max(0,run-4)**2
        cost=penalty+len(route)*.25-sum(active(c) for c in route[:60])
        if best is None or cost<best[0]:best=cost,route
    path=best[1]
    assert len(set(path))==len(path) and all(near(a,b) for a,b in zip(path,path[1:]))
    assert all(c in path for c,(l,n) in grid.items() if l)
    return path
from heapq import heappop, heappush
from collections import deque

def distance(p,q):
    return abs(p[0]-q[0])+abs(p[1]-q[1])

def neighbors(p):
    x,y=p
    for u,v in ((x+1,y),(x,y-1),(x,y+1),(x-1,y)):
        if 0<=u<53 and 0<=v<7:
            yield u,v

def chase(body,goal):
    # Conservative A*: occupied cells stay blocked until the next meal.
    start=body[-1]
    blocked=set(body)
    queue=[(distance(start,goal),0,start)]
    parent={start:None}
    cost={start:0}
    while queue:
        _,g,c=heappop(queue)
        if g!=cost[c]:continue
        if c==goal:
            path=[]
            while c!=start:
                path.append(c)
                c=parent[c]
            return path[::-1]
        for q in neighbors(c):
            if q in blocked or cost.get(q,10000)<=g+1:continue
            cost[q]=g+1
            parent[q]=c
            heappush(queue,(g+1+distance(q,goal),g+1,q))
    return []

def snake_length(meals):
    return min(12,4+meals//3)

def plan(grid):
    food={c for c,(l,v) in grid.items() if l}
    if not food:return fallback(grid)
    rng=random.Random(92)
    for trial in range(6):
        left=food.copy()
        body=deque()
        route=[]
        def advance(c):
            route.append(c)
            body.append(c)
            left.discard(c)
            if len(body)>snake_length(len(food)-len(left)):body.popleft()
        # Four starting segments enter from the edge.
        body.extend([(-i,3) for i in range(4,0,-1)])
        advance((0,3))
        while left:
            goals=sorted(left,key=lambda q:(distance(body[-1],q),-grid[q][0],q))[:6]
            if trial:rng.shuffle(goals)
            for goal in goals:
                path=chase(body,goal)
                if not path:continue
                end=next(i for i,q in enumerate(path) if q in left)
                path=path[:end+1]
                future=(list(body)+path)[-snake_length(len(food)-len(left)+1):]
                if len(left)>1 and all(q in future for q in neighbors(path[-1])):continue
                for q in path:advance(q)
                break
            else:break
        if not left:
            first=next(i for i,c in enumerate(route) if c in food)
            return route[max(0,first-8):]
    # Discard incomplete attempts before rendering a guaranteed safe path.
    return fallback(grid)

route=plan(grid)
N=len(route)
steps=N+18
duration=round(steps*.155,3)
angles=[]
for (x,y),(u,v) in zip(route,route[1:]):
    angles.append({(1,0):0,(-1,0):180,(0,1):90,(0,-1):270}[u-x,v-y])
angles=[angles[0] if angles else 0]+angles
turns=[(0,angles[0])]+[((j+1)/steps,v) for j,v in enumerate(angles) if j and v!=angles[j-1]]
print(N,'cells',len(turns)-1,'turns')
def pos(n):return route[n]
for X in range(53):
    for Y in range(7):
        a(f'<rect x="{65+18*X}" y="{103+18*Y}" width="14" height="14" rx="2" fill="{colors[0]}"/>')
def point(n):
    x,y=pos(n)
    return 72+x*18,110+y*18
score=0
events=[(0,0)]
remaining={c for c,(l,v) in grid.items() if l}
body=deque([None]*4)
total_food=len(remaining)
exit_at=[N+14]*N
lengths=[]
for n,c in enumerate(route):
    if n:assert distance(route[n-1],c)==1
    meals=total_food-len(remaining)+int(c in remaining)
    if len(body)==snake_length(meals):
        tail=body.popleft()
        if tail is not None:exit_at[tail]=n
    assert all(i is None or route[i]!=c for i in body)
    body.append(n)
    assert len(body)==snake_length(meals)
    lengths.append(len(body))
    if c not in remaining:continue
    remaining.remove(c)
    x,y=point(n)
    level,num=grid[c]
    t=(n+1)/steps
    score+=num
    events.append((t,score))
    a(f'<g><rect x="{x-7}" y="{y-7}" width="14" height="14" rx="2" fill="{colors[level]}"/><path stroke="#fff" opacity=".32" stroke-width="2" d="M{x-5} {y-5}h9"/><animate attributeName="opacity" dur="{duration}s" repeatCount="indefinite" values="1;0;1" calcMode="discrete" keyTimes="0;{t:.7f};{(N+16)/steps}"/></g>')
    a(f'<path transform="translate({x} {y})" fill="#fff7bf" opacity="0" d="M-2 -10H2V-2H10V2H2V10H-2V2H-10V-2H-2Z"><animate attributeName="opacity" begin="{(n+1)*duration/steps}s" dur="{duration}s" values="1;0;0" keyTimes="0;{0.23/duration};1" repeatCount="indefinite"/></path>')
events.append(((N+16)/steps,0))
for i in range(6):
    for digit in range(10):
        states=[]
        for t,v in events:
            on=int(v//10**i%10==digit)
            if not states or states[-1][1]!=on:states.append((t,on))
        if not any(v for t,v in states):continue
        times=';'.join(str(t) for t,v in states)
        vals=';'.join(str(v) for t,v in states)
        a('<g>'+pixels(str(digit),1030-15*i,30,3,'#6bffde')+f'<animate attributeName="opacity" dur="{duration}s" repeatCount="indefinite" values="{vals}" keyTimes="{times}" calcMode="discrete"/></g>')
assert not remaining
print('Length: 4 ->',lengths[-1], 'Duration:',duration,'Score:',score)
# A segment stays on its square until the moving tail releases it.
for n in range(N-1):
    x,y=point(n)
    color='#ffe451' if n%2 else '#ffad32'
    a(f'<g transform="translate({x} {y})" opacity="0"><rect x="-8" y="-8" width="16" height="16" rx="3" fill="{color}"/><path stroke="#fff7b3" stroke-width="2" d="M-6 -6h12"/><animate attributeName="opacity" values="0;1;0" keyTimes="0;{(n+2)/steps};{(exit_at[n]+1)/steps}" calcMode="discrete" dur="{duration}s" repeatCount="indefinite"/></g>')
coords=';'.join('%d %d'%point(max(0,min(N-1,n-1))) for n in range(steps))
a(f'<g opacity="0"><animateTransform attributeName="transform" type="translate" values="{coords}" calcMode="discrete" dur="{duration}s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;0" keyTimes="0;{1/steps};{(N+15)/steps}" calcMode="discrete" dur="{duration}s" repeatCount="indefinite"/>')
a(f'<g><animateTransform attributeName="transform" type="rotate" dur="{duration}s" repeatCount="indefinite" calcMode="discrete" values="'+';'.join(str(v) for t,v in turns)+'" keyTimes="'+';'.join(str(t) for t,v in turns)+'"/><path fill="#ff518a" d="M9 -2H18V-5H22V-1H19V1H22V5H18V2H9Z"/><rect x="-10" y="-12" width="22" height="24" rx="5" fill="#ffed61"/><path fill="#221331" d="M2 -9h5v6H2ZM2 3h5v6H2Z"/></g>')
a('</g>')
a(f'<text x="40" y="285" font-size="16" fill="#bca9ee">{"@"+user if user else "PLAYER 01  /  DEMO"}</text><text x="1040" y="285" text-anchor="end" fill="#bca9ee" font-size="16">{score:,} CONTRIBUTIONS</text><rect width="1080" height="310" fill="url(#scan)"/></svg>')
assert score==sum(v for l,v in grid.values())
Path('rush.svg').write_text(''.join(s),encoding='utf8')

import hashlib, re
if user:
    svg=Path('rush.svg').read_bytes()
    name='rush-'+hashlib.sha256(svg).hexdigest()[:16]+'.svg'
    readme=Path('README.md')
    md=readme.read_text(encoding='utf8')
    pattern=r'(!\[Byte Rush\]\(\./)(rush(?:-[a-f0-9]{16})?\.svg)\)'
    m=re.search(pattern,md)
    if not m: raise ValueError('Byte Rush image missing')
    Path(name).write_bytes(svg)
    readme.write_text(md[:m.start(2)]+name+md[m.end(2):],encoding='utf8')
    if m[2] not in ('rush.svg',name): Path(m[2]).unlink(missing_ok=True)
