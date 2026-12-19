"""Camera set. Locations are computed in design space (spine frame) from spec.py."""
import math, numpy as np, spec as K
fr_o = np.array(K.SPINE_ORIGIN); a = math.radians(K.SPINE_ANG)
es = np.array([math.cos(a), math.sin(a)]); et = np.array([-math.sin(a), math.cos(a)])
def P(s, t, z): q = fr_o + es * s + et * t; return (float(q[0]), float(q[1]), z)
SUN_AZ = 40
CAMERAS = [
 ("Cam sketch view (from below, SE)", P(2.0, -13.5, -7.2), P(2.8, 0.0, -2.0), dict(lens=30)),
 ("Cam low from the tip", P(13.0, -5.0, -5.5), P(2.0, 0.0, -1.5), dict(lens=28)),
 ("Cam detail seat C1", P(11.2, -3.6, 1.7), P(6.8, 0.0, 0.3), dict(lens=32)),
 ("Cam detail seat C2", P(5.6, -7.2, 4.6), P(6.0, -2.3, 3.4), dict(lens=32)),
 ("Cam aerial", P(14.0, -15.0, 11.0), P(2.5, 0.0, -0.8), dict(lens=32)),
 ("Cam side elevation (ortho)", P(2.5, -30.0, -1.0), P(2.5, 0.0, -1.0), dict(lens=35, ortho=22)),
 ("Cam plan (ortho)", P(2.5, 0.0, 40.0), P(2.5, 0.0, 0.0), dict(lens=35, ortho=24)),
]
