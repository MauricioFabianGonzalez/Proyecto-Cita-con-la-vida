"""Preflight every return-shot pose before expensive rasterization."""
import math
import re
from return_actor import frame
from return_environment import tag

def validate():
    for i in range(144):
        t = i / 24
        scene = frame(t)
        legs = next(e for e in scene.iter() if e.get('id') == 'son_legs')
        assert len(legs) == 6, (i, 'missing leg, sandal or fold')
        for offset in (0, 3):
            leg, shoe, fold = list(legs)[offset:offset+3]
            assert leg.tag == fold.tag == tag('path'), i
            assert shoe.tag == tag('g') and len(shoe) == 1, i
            assert shoe[0].tag == tag('svg'), i
            assert any(e.tag == tag('path') for e in shoe[0].iter()), i
            transform = re.fullmatch(r'translate\(([-\d.]+) ([-\d.]+)\)', shoe.get('transform',''))
            assert transform and all(math.isfinite(float(x)) for x in transform.groups()), i
        for p in legs.iter(tag('path')):
            coords = re.findall(r'-?\d+(?:\.\d+)?(?:e[+-]?\d+)?', p.get('d',''))
            assert coords and all(math.isfinite(float(x)) for x in coords), i
        assert any(e.get('id') == 'son_contact_shadow' for e in scene.iter()), i
    print('144 articulated poses generated without geometry errors')

if __name__ == '__main__':
    validate()
