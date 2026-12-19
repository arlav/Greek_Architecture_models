"""Kavouri house, concept from the Zenetos sketch - every number with a source tag.
[S] read from the sketch (proportions, qualitative)   [P] read from the published plan (existing reconstruction, +-10 %)
[A] assumed / designed here.   Frame: X east, Y north, Z up, Z=0 = main floor finish (as Zenetos_Kavouri_House.ifc)."""
import math

# ---- datum / site
SPINE_ANG   = 45.0            # [P] terrace tip edge is perpendicular to 45 deg (13.04,8.49)-(15.75,5.60)
TIP_CENTRE  = (14.40, 7.05)   # [P] centre of the terrace tip edge
S_TIP       = 6.8             # [P] terrace length measured on the plan from the glazing corner to the tip   (c1 tip station)
SPINE_ORIGIN = (TIP_CENTRE[0] - S_TIP * math.cos(math.radians(SPINE_ANG)),
                TIP_CENTRE[1] - S_TIP * math.sin(math.radians(SPINE_ANG)))
FALL_DEG    = SPINE_ANG - 35  # [A] ground falls to the ESE, 35 deg off the spine (existing model: "slope to the south-east")
SLOPE       = 0.50            # [S] steep hillside (~27 deg): the sketch shows the ground running up under the plate
Z_GROUND_O  = -5.2            # [A] ground level under the spine origin
Z_PLATFORM  = -3.4            # [A] house platform cut into the slope (ground does not rise above this)

# ---- C1: floor cantilever, keel fold
TDECK       = 0.22            # [A] deck plate thickness (flat top, z=0)
C1_S0, C1_S1 = -3.5, S_TIP    # [P/A] backspan over the kitchen end -> tip
C1_W0, C1_W1 = 1.45, 2.00     # [P] half width at root / tip
C1_FULCRUM  = 2.4             # [A] blade B station: ~1/3 of the length, max moment
C1_D_ROOT, C1_D_FUL, C1_D_TIP = 0.55, 1.70, 0.0   # [S/A] fold depth below deck: root, over support, tip (tip = deck only)
KEEL_ETA    = (-1.0, -0.6, -0.25, 0.25, 0.6, 1.0)  # [S] cross-section creases (bowl / keel in the sketch)
KEEL_DEPTH  = (0.0, 0.55, 1.0, 1.0, 0.55, 0.0)

# ---- supports (blades)
BLADE_REVEAL = 0.15           # [S] shadow gap between blade head and fold soffit (floating cue)
BLADE_T      = 0.30           # [A] blade thickness
BLADE_A = dict(s=-0.6, t0=0.1, t1=1.3)     # [A] back-span blade, narrow, staggered to the +t side
BLADE_B = dict(s=C1_FULCRUM, t0=-1.1, t1=0.9)   # [A] fulcrum blade, wide, under the keel
EMBED   = 0.6                 # [A] foundation embed below ground
POLE    = dict(s=C1_FULCRUM + 0.55, t=-1.55, r=0.055)   # [S] thin pole beside the right blade (sketch)
POSTS_S = (0.6, 3.1, 5.4)     # [P] three thin posts along the SE edge (plan dots), deck -> roof

# ---- C2: roof cantilever, corrugated fold
ROOF_TOP    = 3.05            # [P] existing roof slab top
TROOF       = 0.18            # [A]
C2_S0, C2_S1 = -1.0, 8.9      # [S] roof plate runs ~2.1 m beyond the terrace tip (the sketch's upper plate overshoots)
C2_W        = 2.30            # [A] half width, wider than the terrace (shade)
RIB_PITCH, RIB_D, RIB_W = 0.97, 0.42, 0.12   # [S] parallel beams visible at the left of the sketch
BOX = dict(s0=C2_S1 + 0.25, s1=C2_S1 + 2.0, t0=-0.95, t1=0.95, h=0.85)  # [S] slatted box at the right end

# ---- rail -> seat
RAIL = dict(H=1.05, zs=0.45, Lp=0.55, tp=0.05)    # [S/A] guard height, seat height, flap length = seat depth, plate thickness
KNEE_PITCH = 0.9

# ---- expression thresholds checked by check_grammar.py
MIN_VERTICALITY = 8.0         # blade height / thickness
MIN_CANTILEVER_RATIO = 1.3    # cantilever length / back-span
MIN_TAPER = 4.0               # fold depth over support / tip plate thickness
MIN_REVEAL = 0.10
MIN_VOID_TIP = 3.5            # clear height under the tip
