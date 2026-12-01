"""Static empirical win chances from the v12 holdout (35000–35099)."""
import hashlib,itertools
from pathlib import Path
from functools import lru_cache
from arena import ROSTER
from balance import V12
from contact import CORRECTED
from thorns import PRODUCTION

N=100
ROLES=('Leech', 'Venom', 'Orbit', 'Pulse', 'Ember', 'Ricochet', 'Miner', 'Rebound', 'Scatter', 'Fuse', 'Flail', 'Echo', 'Weaver', 'Boomerang', 'Splitter', 'Magnet', 'Constellation', 'Lance', 'Prism', 'Sentinel')
COUNTS=(530, 290, 210, 590, 400, 700, 510, 690, 450, 440, 420, 580, 340, 650, 720, 460, 550, 380, 411, 250, 180, 530, 540, 600, 680, 550, 400, 610, 540, 510, 560, 760, 420, 520, 500, 540, 490, 560, 440, 760, 500, 510, 470, 350, 580, 530, 460, 470, 520, 510, 440, 460, 490, 440, 340, 480, 440, 440, 400, 390, 520, 420, 540, 380, 480, 330, 340, 400, 440, 390, 480, 600, 610, 540, 370, 550, 530, 570, 540, 640, 440, 420, 500, 550, 550, 390, 620, 550, 400, 530, 320, 410, 640, 550, 460, 380, 360, 430, 690, 610, 520, 400, 550, 560, 590, 540, 660, 420, 470, 480, 570, 510, 420, 360, 590, 480, 520, 460, 590, 320, 320, 470, 450, 380, 340, 640, 540, 500, 500, 640, 390, 400, 500, 460, 440, 630, 570, 540, 640, 700, 490, 590, 540, 650, 550, 400, 430, 480, 530, 340, 420, 440, 460, 460, 590, 560, 630, 450, 490, 520, 510, 520, 450, 520, 420, 350, 490, 440, 410, 471, 380, 300, 380, 310, 380, 370, 360, 490, 410, 430, 560, 452, 560, 550, 530, 590, 590, 500, 470, 460)
SOURCES={'arena.py': '1e909054978efb1d46eb4cc5b01e9daa3b739ac8e60bc7afcc8fb2af7972ef50', 'advanced.py': '7dd5be92d0ff95ed4e72011a586a803cc027b675d5a256edf9360092bbdb410d', 'balance.py': 'b88b9740cb80248511fabb691761d42573d808bd6abdff97db053fba4ce80407', 'contact.py': 'c484db74df2e62f00aa992e951c1984878bad7b580c5d859dd831b58ba4bf62f', 'expansion.py': 'f0f69c1551e3d2fcc63cb895f5130d45dac55d527046ac277703ac663a3051d5', 'projectiles.py': '89b4abe0c195a21115726b0f782039bf99588d56e06442846150edcfc3e2bae6', 'thorns.py': '8b3a4fe1d98fda5726428d6d0b7b7da7a161d671a7530984440e5c5b4316a735', 'special.py': '6864610f86045e90dd3360ed20c3b88fa40f5e2a96ca7989761fb426e1ed1722', 'final_roster.py': '3a9d0511cbe81c5a6035169f8b3702981af5a42f136b70287e37c53d4ce30c9a'}

@lru_cache(maxsize=1)
def verified_table():
    root=Path(__file__).resolve().parent
    if tuple(ROSTER)!=ROLES or len(COUNTS)!=190:raise ValueError('Win chance roster mismatch')
    if any(hashlib.sha256((root/name).read_bytes()).hexdigest()!=digest for name,digest in SOURCES.items()):raise ValueError('Win chance audit is stale; re-audit combat sources')
    table={}
    for (a,b),encoded in zip(itertools.combinations(ROLES,2),COUNTS):
        first,draw=divmod(encoded,10);second=N-first-draw
        if min(first,second,draw)<0:raise ValueError('Invalid audit counts')
        table[a,b]=(first,second,draw);table[b,a]=(second,first,draw)
    return table

def chances(roles,*,size,radius,balance,motion,thorn_rules,anti_stagnation):
    if (size,radius,balance,motion,thorn_rules,anti_stagnation)!=(500,42.5,V12,CORRECTED,PRODUCTION,True):raise ValueError('Win chance audit does not match fight settings')
    try:return verified_table()[tuple(roles)]
    except KeyError:raise ValueError('Win chances require distinct audited fighters') from None

def upset_label(counts,winner):
    if winner not in (0,1) or counts[winner]>30:return None
    return f'UPSET  /  {counts[winner]}% WIN CHANCE'

def draw_chances(d,counts,colors,x,cx,width,font,fit_font):
    a,b,draw=counts
    for i,p in enumerate((a,b)):
        d.text((x+width*(.25+.5*i),275),f'{p}%',font=fit_font(font,f'{p}%',width*.25,start=29),anchor='mm',fill=colors[i])
    label='WIN CHANCE' if not draw else f'{draw}% DRAW'
    d.text((cx,269),label,font=fit_font(font,label,width*.28,start=15),anchor='mm',fill=(206,214,226))
    d.text((cx,285),'100 SIMS' if not draw else '100 SIMS / WIN %',font=fit_font(font,'100 SIMS / WIN %',width*.28,start=12),anchor='mm',fill=(149,161,178))
    left=x;right=x+width
    for count,color in ((a,colors[0]),(draw,(133,143,157)),(b,colors[1])):
        if count:
            end=min(right,left+width*count/N)
            d.rectangle((left,297,end,301),fill=color);left=end
