"""Motion quality metrics for captured replays, independent of fighter abilities."""
import math
from collections import deque
from arena import HZ

def metrics(result,radius=42.5):
    frames=result['frames']; longest=0; gap=0; streak=[0,0]; axis=0; prev=None
    for frame in frames:
        step,positions,hp,_,latch,*_=frame
        if prev is not None:
            dt=(step-prev[0])/HZ
            gap=gap+dt if hp==prev[2] else 0;longest=max(longest,gap)
            for i,p in enumerate(positions):
                d=[p[j]-prev[1][i][j] for j in range(2)];speed=math.hypot(*d)
                streak[i]=streak[i]+dt if not latch and not prev[4] and speed>1e-8 and min(map(abs,d))/speed<.06 else 0
                axis=max(axis,streak[i])
        prev=frame
    # Count recurring wall contacts, including diagonal periodic paths.
    seen={};repeats=0; bounces=0; impacts=deque();max_burst=0
    for step,kind,side,x,y,*_ in result['events']:
        if kind=='impact':
            while impacts and step-impacts[0]>=HZ*.25:impacts.popleft()
            impacts.append(step);max_burst=max(max_burst,len(impacts))
        if kind!='bounce':continue
        bounces+=1
        # Use full contact position; compare recent impacts of same fighter.
        history=seen.setdefault(side,[])
        if any(math.dist((x,y),p)<radius*.45 for p in history[-8:]):repeats+=1
        history.append((x,y))
    return dict(longest_idle=round(longest,4),near_axis=round(axis,4),repeat_fraction=repeats/max(1,bounces),max_impact_burst=max_burst)
