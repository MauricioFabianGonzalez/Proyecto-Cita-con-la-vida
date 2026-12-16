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
        assert len(legs) == 4, (i, 'missing leg or sandal')
        for p in legs:
            assert p.tag == tag('path')
            coords = re.findall(r'-?\d+(?:\.\d+)?(?:e[+-]?\d+)?', p.get('d',''))
            assert coords and all(math.isfinite(float(x)) for x in coords), i
        assert any(e.get('id') == 'son_contact_shadow' for e in scene.iter()), i
    print('144 articulated poses generated without geometry errors')

if __name__ == '__main__':
    validate()
