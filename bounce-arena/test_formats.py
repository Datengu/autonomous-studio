"""Deterministic bracket, round-robin and resume validation; no external services."""
import collections,itertools,json,pathlib,tempfile,unittest
from unittest.mock import patch
from arena import ROSTER
from contact import LEGACY
from balance import V6
from source_version import fingerprint
from cup import plan as cup_plan
from session import schedule,plan,build

class Formats(unittest.TestCase):
    def test_schedule(self):
        for n in range(6,len(ROSTER)+1):
            roles=list(ROSTER)[:n]
            for seed in range(100):
                rounds=schedule(roles,seed);pairs=sum(rounds,[])
                self.assertEqual(len(pairs),n*(n-1)//2)
                self.assertEqual(set(map(frozenset,pairs)),set(map(frozenset,itertools.combinations(roles,2))))
                self.assertTrue(all(len(set(sum((list(p) for p in r),[])))==2*(n//2) for r in rounds))
                self.assertTrue(all(not set(a)&set(b) for a,b in zip(pairs,pairs[1:])))
                counts=collections.Counter(p[0] for p in pairs)
                self.assertTrue(all(counts[k] in ((n-1)//2,n//2) for k in roles))

    def test_real_plans(self):
        roles=tuple(ROSTER)[:10]
        a=plan(roles,10000,schedule_seed=21)
        self.assertEqual(a,plan(roles,10000,schedule_seed=21))
        self.assertEqual(len(a['matches']),45)
        self.assertEqual(len(set(x['seed'] for x in a['matches'])),45)
        for x in a['matches']:
            self.assertLessEqual(x['seed_window'][0],x['seed'])
            self.assertLessEqual(x['seed'],x['seed_window'][1])
            self.assertLessEqual(x['activity']['longest_combat_gap'],8)
            self.assertLessEqual(x['activity']['first_damage'],5)
        p=cup_plan(('Venom','Miner','Ember','Scatter'),9700)
        self.assertEqual(p,cup_plan(('Venom','Miner','Ember','Scatter'),9700))
        self.assertEqual(p['rounds'][2]['roles'],[m['winner'] for m in p['rounds'][:2]])
        self.assertEqual(p['champion'],p['rounds'][-1]['winner'])

    def test_first_qualifier_not_best_score(self):
        calls=[]
        def fake(seed,roles,**kwargs):
            calls.append(seed)
            if seed%10==0:return None
            return dict(seed=seed,roles=list(roles),winner=roles[1],winner_side=1,score=-5)
        with patch('cup.candidate',fake):
            p=cup_plan(('Venom','Miner','Ember','Scatter'),100,count=10)
        self.assertEqual(calls,[100,101,110,111,120,121])
        self.assertEqual(p['rounds'][-1]['roles'],['Miner','Scatter'])
        self.assertEqual(p['champion'],'Scatter')

    def test_bad_requests(self):
        with self.assertRaises(ValueError):schedule(tuple(ROSTER)[:4],0)
        with self.assertRaises(ValueError):schedule(tuple(ROSTER)[:5],0)
        with self.assertRaises(ValueError):cup_plan(('Fuse','Fuse','Ember','Scatter'),0)
        with patch('cup.candidate',return_value=None):
            with self.assertRaises(RuntimeError):cup_plan(('Fuse','Pulse','Ember','Scatter'),0,count=2)
        with patch('session.candidate',return_value=None):
            with self.assertRaises(RuntimeError):plan(tuple(ROSTER),0,count=2,limit=1)

    def test_resume_control_flow(self):
        # Real simulator, mocked media rendering and verification for quick control-flow test.
        rendered=[]
        def fake_render(seed,roles,out,*args,**kw):
            rendered.append(seed);pathlib.Path(out).write_bytes(str(seed).encode())
        def fake_verify(path,expected,quality):
            return dict(seconds=expected,bytes=path.stat().st_size,sha256=path.read_bytes().hex())
        with tempfile.TemporaryDirectory() as tmp,patch('session.render',fake_render),patch('session.verify_video',fake_verify):
            path=pathlib.Path(tmp);roles=tuple(ROSTER)[:10];kw=dict(schedule_seed=21,limit=2,quality='draft',render_limit=1,motion=LEGACY,balance=V6)
            a=build(path,roles,10000,**kw);self.assertEqual(a['status'],'partial')
            first=path/'match-001.mp4';stamp=first.stat().st_mtime_ns;blob=first.read_bytes()
            b=build(path,roles,10000,**kw);self.assertEqual(b['status'],'complete')
            self.assertEqual(first.stat().st_mtime_ns,stamp);self.assertEqual(first.read_bytes(),blob)
            self.assertEqual(rendered,[10000,10040]);self.assertEqual((path/'playlist.m3u').read_text().count('#EXTINF:'),2)
            with self.assertRaises(ValueError):build(path,roles,10001,**kw)
            with patch('session.fingerprint',return_value='changed'):
                with self.assertRaisesRegex(ValueError,'source changed'):build(path,roles,10000,**kw)
            first.write_bytes(b'corrupt')
            with self.assertRaises(ValueError):build(path,roles,10000,**kw)

if __name__=='__main__':unittest.main()
