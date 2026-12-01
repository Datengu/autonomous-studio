"""Compact, spoiler-free tournament progression; purely presentation state."""
from arena import ROSTER
from video_presentation import VIVID_COLORS,fit_font
GOLD=(255,207,92)

def cup_context(entrants,previous):
    entrants=tuple(entrants);previous=tuple(previous)
    if len(entrants)!=4 or len(set(entrants))!=4 or any(x not in ROSTER for x in entrants):raise ValueError('invalid cup entrants')
    if len(previous)>2 or any(w not in entrants[2*i:2*i+2] for i,w in enumerate(previous)):raise ValueError('invalid semifinal winners')
    return entrants,previous

def progression(context,roles,winner=None):
    entrants,previous=cup_context(*context);round_no=len(previous)
    expected=entrants[2*round_no:2*round_no+2] if round_no<2 else previous
    if tuple(roles)!=expected or winner is not None and winner not in expected:raise ValueError('cup progression does not match battle')
    advanced=previous+((winner,) if winner is not None and round_no<2 else ())
    champion=winner if round_no==2 else None
    states=[]
    for i,name in enumerate(entrants):
        if champion:state='champion' if name==champion else 'out'
        elif i//2<len(advanced):state='advanced' if name==advanced[i//2] else 'out'
        elif i//2==round_no:state='active'
        else:state='waiting'
        if round_no==2 and winner is None and name in previous:state='active'
        states.append((name,state))
    return states

def draw_progress(d,context,roles,winner,x,width,font):
    states=progression(context,roles,winner);gap=6;cell=(width-3*gap)/4
    for i,(name,state) in enumerate(states):
        a=x+i*(cell+gap);b=a+cell;c=VIVID_COLORS.get(name,ROSTER[name]['color'])
        edge=GOLD if state=='champion' else c if state in ('active','advanced') else (68,76,89)
        label={'active':'IN FIGHT','advanced':'ADVANCED','waiting':'NEXT','out':'OUT','champion':'CHAMPION'}[state]
        d.rounded_rectangle((a,105,b,150),5,fill=(12,16,24),outline=edge,width=2 if state in ('active','champion') else 1)
        d.text(((a+b)/2,119),name.upper(),font=fit_font(font,name.upper(),cell-12,start=17,min_size=8),anchor='mm',fill=edge)
        d.text(((a+b)/2,138),label,font=fit_font(font,label,cell-12,start=11,min_size=8),anchor='mm',fill=(180,190,203) if state!='champion' else GOLD)
