"""Draw a layered ink landscape for the Space masthead."""
from pathlib import Path
import random,math
rng=random.Random(1442)
r=rng.random
out=['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 342" fill="none">
<defs>
 <linearGradient id="fog" x2="0" y2="1"><stop stop-color="#434946"/><stop offset=".9" stop-color="#9e9f91" stop-opacity=".1"/></linearGradient>
 <linearGradient id="edge"><stop stop-color="white" stop-opacity="0"/><stop offset=".43" stop-color="white"/></linearGradient>
 <mask id="fade"><path fill="url(#edge)" d="M0 0H880V342H0Z"/></mask>
 <filter id="paper" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".06 .18" numOctaves="4" seed="29" result="cloud"/><feDisplacementMap in="SourceGraphic" in2="cloud" scale="6"/></filter>
</defs><g mask="url(#fade)"><circle fill="#b13922" opacity=".88" cx="546" cy="94" r="47"/>''']
def path(d,color,opacity=1,w=0):
    out.append(f'<path d="{d}" '+(f'fill="{color}"' if not w else f'stroke="{color}" stroke-linecap="round" stroke-width="{w:.2f}"')+f' opacity="{opacity:.2f}"/>')
def rock(points,scale,opacity,ink,base):
    xs=[]
    for (a,b),(c,d) in zip(points,points[1:]):
        for x in range(a,c,2):
            u=(x-a)/(c-a)
            y=b*(1-u)+d*u+scale*(math.sin(x*.16)*1.5+math.sin(x*.51)+r()*3+math.sin(x*.08))
            xs.append((x,y))
    edge='M'+' '.join('%d %.1f'%p for p in xs)
    out.append('<g filter="url(#paper)">')
    path(edge+f' L{xs[-1][0]} {base} L{xs[0][0]} {base}Z','url(#fog)',opacity)
    strokes=[]
    for x,y in xs:
        if y>base-6 or r()>.52:continue
        h=(base-y)*r()*.74
        k=1 if x>705 else -1
        strokes.append('M%d %.1fl%.1f %.1f %.1f %.1f'%(x,y+1,k*h*.19,h*.36,k*h*.48,h*.6))
    path(''.join(strokes),ink,opacity*.26,1.4)
    out.append('</g>')
rock([(22,217),(165,150),(254,196),(362,118),(398,149),(438,124),(495,165),(557,128),(656,186),(800,116),(901,181)],2,.23,'#7b8078',252)
rock([(40,232),(263,201),(299,162),(334,175),(372,131),(402,181),(423,191),(494,159),(551,198),(585,162),(656,122),(687,117),(718,64),(741,91),(791,25),(837,115),(892,71)],2.5,.5,'#485154',258)
rock([(316,253),(386,208),(441,201),(515,241),(580,189),(605,191),(665,147),(697,134),(722,173),(748,147),(785,166),(812,126),(895,94)],2,.64,'#303735',265)
rock([(599,269),(625,234),(685,213),(709,197),(726,187),(757,186),(791,212),(825,180),(887,146)],1.6,.92,'#1c2727',281)
for i in range(66):
    x=rng.randint(172,850)
    y=rng.randint(251,311)
    path(f'M{x} {y}h{rng.randint(4,109)}','#57605a',r()*.26,.3+r()*.7)
def tree(x,y,h):
    path(f'M{x} {y}l{h*.04:.1f} {-h:.1f}','#26322e',.89,h*.037)
    for j in range(7):
        w=h*(.08+j*.016)
        cy=y-h*(.99-j*.102)
        path('M%.1f %.1fl%.1f %.1fl%.1f %.1fl%.1f %.1fZ'%(x,cy-h*.10,-w,h*.2,w*.86,-h*.044,w*1.28,h*.06),'#24322d',.66+r()*.29)
for j in range(35):
    x=rng.randint(616,842)
    if 711<x<758:continue
    tree(x,226-37*math.sin((x-620)*.012)+r()*8,rng.randint(9,41))
out.append('<g fill="#2d3530" transform="translate(736 190)">')
for level in range(4):
    y=-level*13-8
    w=27-level*4
    path(f'M{-w*.47} {y+12}v-14h{w*.94}v14z','#2f3633')
    path(f'M{-w} {y-4} Q{-w*.64} {y+1} 0 {y-12} Q{w*.64} {y+1} {w} {y-4} L{w-5} {y+1} H{-w+5}Z','#202925')
    for j in [-1,0,1]:path(f'M{int(w*j*.27)-1} {y+2}h2v6h-2Z','#f9f1d9',.65)
path('M0 -55v-18','#29302e',1,1.3)
out.append('</g>')
for x,y,k in [(380,101,.9),(407,91,.73),(425,77,1.02),(445,88,.62),(397,110,.44),(466,68,.5)]:
    out.append(f'<g transform="translate({x} {y}) scale({k}) rotate(-11)"><path fill="#28312e" d="M-12 -4Q-5 -5 0 0Q3 -6 13 -7 Q4 -4 0 3Q-6 -2 -12 -4Z"/></g>')
path('M472 277 Q503 282 547 274 L539 281 L486 284Z','#333f38')
path('M504 279l-1 -23m1 7l9 8m-10 -8l-12 8m8 -2l-1 10m8 -10l2 10','#303932',1,2.1)
path('M496 258l7 -6 7 5zM496 274l7 -14 6 13z','#25312e')
path('M488 264l42 26','#26332d',1,1)
out.append('</g></svg>')
Path('release/space/landscape.svg').write_text('\n'.join(out))
