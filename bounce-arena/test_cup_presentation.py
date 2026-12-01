import itertools,unittest
from PIL import Image
from scaled_draw import ScaledDraw
from arena import ROSTER
from cup_presentation import cup_context,progression,draw_progress
from render_minimal import FONT

class CupPresentation(unittest.TestCase):
    def test_all_bracket_paths(self):
        entrants=('Lance','Prism','Orbit','Flail')
        self.assertEqual(dict(progression(cup_context(entrants,()),entrants[:2])),dict(Lance='active',Prism='active',Orbit='waiting',Flail='waiting'))
        for a,b in itertools.product(entrants[:2],entrants[2:]):
            after_first=dict(progression(cup_context(entrants,()),entrants[:2],a))
            self.assertEqual(after_first[a],'advanced');self.assertEqual(after_first[b],'waiting')
            next_round=dict(progression(cup_context(entrants,(a,)),entrants[2:]))
            self.assertEqual(next_round[a],'advanced');self.assertEqual(next_round[b],'active')
            after_second=dict(progression(cup_context(entrants,(a,)),entrants[2:],b))
            self.assertEqual([k for k,v in after_second.items() if v=='advanced'],[a,b])
            final=dict(progression(cup_context(entrants,(a,b)),(a,b)))
            self.assertEqual([k for k,v in final.items() if v=='active'],[a,b]);self.assertNotIn('champion',final.values())
            for winner in (a,b):
                states=dict(progression(cup_context(entrants,(a,b)),(a,b),winner))
                self.assertEqual(states[winner],'champion');self.assertEqual(list(states.values()).count('out'),3)
    def test_invalid_contexts(self):
        e=('Lance','Prism','Orbit','Flail')
        for previous in [('Orbit',),('Lance','Prism'),('Lance','Orbit','Flail')]:
            with self.assertRaises(ValueError):cup_context(e,previous)
        with self.assertRaises(ValueError):progression(cup_context(e,()),e[2:])
        with self.assertRaises(ValueError):progression(cup_context(e,()),e[:2],'Orbit')
    def test_draw_all_names(self):
        names=list(ROSTER)
        for i in range(0,len(names),4):
            entrants=tuple(names[i:i+4]);ctx=cup_context(entrants,())
            for width in (400,600,660):
                d=ScaledDraw(Image.new('RGB',(720,180)),1)
                draw_progress(d,ctx,entrants[:2],None,20,width,FONT)
                draw_progress(d,ctx,entrants[:2],entrants[0],20,width,FONT)
if __name__=='__main__':unittest.main()
