"""Independent 2D leg pose helper for illustrated V7, coordinates in pixels.
No external dependencies. Run directly to check planted-foot geometry.
"""
import math

def knee_position(hip, ankle, thigh, shin, bend=1):
    """Return knee for a fixed ankle; reject unreachable poses instead of sliding."""
    dx, dy = ankle[0]-hip[0], ankle[1]-hip[1]
    d = math.hypot(dx, dy)
    if d < 1e-8 or d > thigh+shin or d < abs(thigh-shin):
        raise ValueError("Unreachable ankle: adjust hip trajectory")
    a = (thigh*thigh-shin*shin+d*d)/(2*d)
    h = math.sqrt(max(0, thigh*thigh-a*a))
    ux, uy = dx/d, dy/d
    return hip[0]+a*ux-bend*h*uy, hip[1]+a*uy+bend*h*ux

def ankle_path(start, end, phase, lift=18, stance=0.6):
    """Hold world-space contact during stance, then swing smoothly to next contact."""
    p = max(0., min(1., phase))
    if p <= stance:
        return start
    t = (p-stance)/(1-stance)
    s = t*t*(3-2*t)
    return (start[0]+(end[0]-start[0])*s,
            start[1]+(end[1]-start[1])*s-lift*math.sin(math.pi*t)**2)

if __name__ == "__main__":
    start, end = (100, 200), (150, 200)
    for i in range(61):
        assert ankle_path(start,end,i/100)==start
    assert ankle_path(start,end,1)==end
    for i in range(101):
        p=i/100
        ankle=ankle_path(start,end,p)
        hip=(90+50*p,125)
        knee=knee_position(hip,ankle,45,45)
        assert abs(math.dist(hip,knee)-45)<1e-6
        assert abs(math.dist(knee,ankle)-45)<1e-6
    print("Foot contact and bone lengths OK")
