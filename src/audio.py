"""Original procedural stereo effects, generated without third-party audio assets."""
from array import array
import math, random, sys, wave
from timing import FPS, INTRO_FRAMES, ATTACK_FRAMES, IMPACT_FRAME, SAMPLE_RATE, SAMPLES_PER_FRAME, frame_count

def write_soundtrack(replay,path):
    count=frame_count(len(replay['events']))*SAMPLES_PER_FRAME
    left=array('f',[0.0])*count;right=array('f',[0.0])*count
    rng=random.Random(replay['seed'])
    def sound(start,duration,f0,f1,amplitude,noise=0,pan=0):
        first=round(start*SAMPLE_RATE);length=round(duration*SAMPLE_RATE)
        l=math.sqrt((1-pan)/2);r=math.sqrt((1+pan)/2)
        for i in range(length):
            at=first+i
            if at>=count:break
            t=i/SAMPLE_RATE;u=i/length
            envelope=min(1,t/.004)*math.exp(-3*u)*(1-u)
            phase=2*math.pi*(f0*t+(f1-f0)*t*t/(2*duration))
            tone=(math.sin(phase)+.2*math.sin(2*phase))/1.2
            value=amplitude*envelope*((1-noise)*tone+noise*rng.uniform(-1,1))
            left[at]+=value*l;right[at]+=value*r
    for at,freq in ((.05,330),(.20,440),(.35,550)):
        sound(at,.16,freq,freq*1.08,.23)
    units={f'{side}:{i}':dict(u) for side,t in enumerate(replay['teams']) for i,u in enumerate(t)}
    role_freq={'Guardian':165,'Striker':620,'Brawler':260}
    for index,e in enumerate(replay['events']):
        start=(INTRO_FRAMES+index*ATTACK_FRAMES)/FPS
        impact=start+IMPACT_FRAME/FPS
        attacker=units[e['from']];target=units[e['to']]
        pan=-.65 if e['from'].startswith('0:') else .65
        f=role_freq.get(attacker['name'],260)
        sound(start,.15,f,f*1.8,.16,.35,pan)
        sound(impact,.14,150+e['damage']*4,65,min(.55,.20+e['damage']*.025),.45,-pan)
        target['hp']-=e['damage']
        if target['hp']==0:sound(impact+.04,.22,105,38,.34,.2,-pan)
    end=(INTRO_FRAMES+len(replay['events'])*ATTACK_FRAMES)/FPS
    notes=(392,523,659) if replay['winner']!='draw' else (330,294,262)
    for i,f in enumerate(notes):sound(end+.12+i*.15,.36,f,f,.28)
    assert all(units[u['id']]['hp']==u['hp'] for u in replay['units'])
    peak=max(max(map(abs,left)),max(map(abs,right)))
    gain=min(1,.85/max(peak,1e-9))
    pcm=array('h')
    for l,r in zip(left,right):pcm.extend((round(l*gain*32767),round(r*gain*32767)))
    if sys.byteorder!='little':pcm.byteswap()
    with wave.open(str(path),'wb') as file:
        file.setnchannels(2);file.setsampwidth(2);file.setframerate(SAMPLE_RATE);file.writeframes(pcm.tobytes())
    return {'samples':count,'peak':peak*gain,'seconds':count/SAMPLE_RATE}
