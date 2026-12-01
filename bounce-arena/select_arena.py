"""Rank genuine fights by duration, activity, health margins and comeback potential."""
import argparse, json, math
from collections import Counter
from contact import MOTIONS,CORRECTED
from arena import simulate, ROSTER, MAX_TIME
from dataclasses import asdict
from motion_quality import metrics
from thorns import LEGACY, PRODUCTION
from balance import BALANCES,V12

STYLES=('classic','comeback','nail-biter','demolition','back-and-forth')

def story_features(r):
    # A lead must cross a 7 HP margin to count; tiny oscillations are not reversals.
    lead=0;changes=0;both_low=100.
    for state in r['frames']:
        a,b=state[2];diff=a-b
        new=1 if diff>=7 else -1 if diff<=-7 else 0
        if new:
            if lead and lead!=new:changes+=1
            lead=new
        if min(a,b)>0:both_low=min(both_low,max(a,b))
    return dict(lead_changes=changes,both_lowest_live_hp=both_low)

def story_score(style,hp,deficit,features,ability_count,duration):
    if not 8<=duration<=45:return None
    if style=='comeback' and deficit>=30:
        value=deficit/50+(100-hp)/200
    elif style=='nail-biter' and hp<=10 and features['both_lowest_live_hp']<=15:
        value=2-hp/20-features['both_lowest_live_hp']/30
    elif style=='demolition' and hp>=65 and deficit<=8:
        value=hp/50-deficit/20
    elif style=='back-and-forth' and features['lead_changes']>=2:
        value=min(6,features['lead_changes'])*.4+(100-hp)/150
    else:return None
    return value+min(ability_count,20)*.025-abs(duration-25)/70

def candidate(seed, roles, *, size=500, radius=42.5, thorn_rules=PRODUCTION,anti_stagnation=True,balance=V12,motion=CORRECTED,max_combat_gap=8.,max_opening=5.,style="classic"):
    if style not in STYLES:raise ValueError('invalid video style')
    if style!='classic':
        max_combat_gap=min(max_combat_gap,6.);max_opening=min(max_opening,3.5)
    r=simulate(seed,roles,True,size=size,radius=radius,thorn_rules=thorn_rules,anti_stagnation=anti_stagnation,balance=balance,capture_activity=True,motion=motion)
    if not r['finished'] or r['winner'] is None:return None
    activity=r['activity']
    if activity['first_damage'] is None or activity['first_damage']>max_opening or activity['longest_combat_gap']>max_combat_gap:return None
    w=r['winner']; hp=r['hp'][w]; duration=r['seconds']; counts=Counter(e[1] for e in r['events'])
    if style!='demolition' and min(r['damage'])<15:return None
    if style=='demolition' and r['damage'][w]<85:return None
    deficit=max(state[2][1-w]-state[2][w] for state in r['frames'])
    ability_count=sum(counts[k] for k in ('blade','shock','latch','poison','clash','cut','shatter','burn','blast','ram','shot_hit','fuse_hit','flail_hit','echo_hit','silk_hit','boom_hit','mini_hit','magnet_hit','star_hit','lance_hit','prism_hit'))
    # Heuristic only: no viewership or retention claims. Prefer close active fights under 50s.
    score=(1-hp/100)+max(0,deficit)/100+min(ability_count,20)*.025-abs(duration-28)/70
    if duration>=50:score-=.35
    features=None
    if style!='classic':
        features=story_features(r);score=story_score(style,hp,deficit,features,ability_count,duration)
        if score is None:return None
    motion_stats=metrics(r,radius)
    if anti_stagnation and motion_stats["near_axis"]>3:return None
    if motion_stats["max_impact_burst"]>8:return None
    score-=.04*max(0,activity["longest_combat_gap"]-3)+.5*motion_stats["repeat_fraction"]+ .08*motion_stats["near_axis"]
    result=dict(size=size,radius=radius,thorn_rules=asdict(thorn_rules),anti_stagnation=anti_stagnation,balance=balance.name,motion_version=motion,seed=seed,roles=list(roles),winner=roles[w],winner_side=w,seconds=duration,remaining_hp=hp,max_deficit=deficit,damage=r['damage'],events=dict(counts),score=score,motion=motion_stats,activity=activity,quality_limits=dict(max_combat_gap=max_combat_gap,max_opening=max_opening,max_impact_burst=8))
    if features is not None:result.update(style=style,story=features)
    return result

def rank(roles,start=0,count=100,*,size=500,radius=42.5,thorn_rules=PRODUCTION,anti_stagnation=True,balance=V12,motion=CORRECTED,max_combat_gap=8.,max_opening=5.,style="classic"):
    if len(roles)!=2 or any(r not in ROSTER for r in roles):raise ValueError('Invalid fighters')
    if not isinstance(start,int) or start<0 or not isinstance(count,int) or not 1<=count<=1000:raise ValueError('Invalid range')
    results=[candidate(s,roles,size=size,radius=radius,thorn_rules=thorn_rules,anti_stagnation=anti_stagnation,balance=balance,motion=motion,max_combat_gap=max_combat_gap,max_opening=max_opening,style=style) for s in range(start,start+count)]
    return sorted((r for r in results if r),key=lambda r:(-r['score'],r['seed']))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('first',choices=ROSTER);p.add_argument('second',choices=ROSTER);p.add_argument('--start',type=int,default=100);p.add_argument('--count',type=int,default=100);p.add_argument('--top',type=int,default=5);p.add_argument('--size',type=float,default=500);p.add_argument('--radius',type=float,default=42.5);p.add_argument('--legacy',action='store_true');p.add_argument('--original-motion',action='store_true');p.add_argument('--balance',choices=BALANCES,default='v12');p.add_argument('--motion',choices=MOTIONS,default=CORRECTED);p.add_argument('--style',choices=STYLES,default='classic');a=p.parse_args()
    if not 1<=a.top<=20:p.error('top must be 1–20')
    print(json.dumps(rank((a.first,a.second),a.start,a.count,size=a.size,radius=a.radius,thorn_rules=LEGACY if a.legacy else PRODUCTION,anti_stagnation=not a.original_motion,balance=BALANCES[a.balance],motion=a.motion,style=a.style)[:a.top],indent=2))
