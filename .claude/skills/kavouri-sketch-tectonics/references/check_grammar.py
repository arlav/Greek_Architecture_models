"""Grammar QA: does the model express what the sketch is about?   python check_grammar.py parts.json
Geometry sanity (closed, positive volume) + expression metrics (verticality, floating) + rule coverage."""
import sys, json, numpy as np, spec as K
from tgrammar import volume, is_closed
d = json.load(open(sys.argv[1])); m = d["metrics"]; bad = 0
def chk(label, ok, info=""):
    global bad; print(("PASS " if ok else "FAIL ") + label, info); bad += (not ok)
open_, neg, tot = [], [], 0
for p in d["parts"]:
    if p["cls"] == "IfcGeographicElement": continue
    tot += 1; V = np.array(p["V"]); F = [tuple(t) for t in p["F"]]
    if not is_closed(V, F): open_.append(p["name"])
    if volume(V, F) <= 1e-6: neg.append(p["name"])
chk("all solids closed", not open_, f"{tot} solids; open: {open_[:4]}")
chk("all solids have positive volume", not neg, f"bad: {neg[:4]}")
chk("verticality index (blade height / thickness)", m["verticality"] >= K.MIN_VERTICALITY, f"{m['verticality']:.1f} (min {K.MIN_VERTICALITY}); heights {m['blade_heights']}")
chk("cantilever ratio (cantilever / back-span)", m["cantilever_ratio"] >= K.MIN_CANTILEVER_RATIO, f"{m['cantilever_ratio']:.2f} (min {K.MIN_CANTILEVER_RATIO})")
chk("fold taper (depth over support / tip plate)", m["taper"] >= K.MIN_TAPER, f"{m['taper']:.1f} (min {K.MIN_TAPER})")
chk("reveal gap under blade heads", m["reveal"] >= K.MIN_REVEAL, f"{m['reveal']} m")
chk("void under the tip", m["void_under_tip"] >= K.MIN_VOID_TIP, f"{m['void_under_tip']:.1f} m (min {K.MIN_VOID_TIP})")
chk("roof overshoots the terrace (second cantilever)", m["roof_overshoot"] > 1.0, f"{m['roof_overshoot']:.1f} m")
chk("crease beams derived from the fold", m["creases_c1"] >= 4 and m["ribs_c2"] >= 4, f"C1 {m['creases_c1']} creases, C2 {m['ribs_c2']} ribs")
chk("both rails unfold into seats", m["seat_zone_c1"] > 1.0 and m["seat_zone_c2"] > 1.0, f"seat length C1 {m['seat_zone_c1']:.1f} m, C2 {m['seat_zone_c2']:.1f} m")
rules = {p["rule"].split()[0] for p in d["parts"]}
need = {"R0", "R3", "R4", "R4b", "R5", "R6", "R7"}
chk("rule coverage", need <= rules, f"missing {sorted(need - rules)}")
print("GRAMMAR OK" if not bad else f"{bad} FAILED"); sys.exit(1 if bad else 0)
