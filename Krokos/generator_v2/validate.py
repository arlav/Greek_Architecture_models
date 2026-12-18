import sys, ifcopenshell, ifcopenshell.validate, ifcopenshell.geom, multiprocessing, logging, collections
fn = sys.argv[1]
f = ifcopenshell.open(fn)
log = ifcopenshell.validate.json_logger()
ifcopenshell.validate.validate(f, log, express_rules=False)
print("schema issues:", len(log.statements))
for s in log.statements[:15]:
    print("  ", str(s)[:300])
st = ifcopenshell.geom.settings()
it = ifcopenshell.geom.iterator(st, f, multiprocessing.cpu_count())
ok = 0; bad = collections.Counter()
if it.initialize():
    while True:
        ok += 1
        if not it.next():
            break
reps = [p for p in f.by_type("IfcProduct") if p.Representation and not p.is_a("IfcOpeningElement")]
print("shapes ok:", ok, "of", len(reps))
