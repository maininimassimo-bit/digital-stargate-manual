"""Run the pinned legacy clock cases and attacks on the 288-slot review binding."""
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

module_path, clock_path, legacy_test, roster_path, report = map(Path, sys.argv[1:])
module = runpy.run_path(str(module_path))
source = legacy_test.read_bytes()
if module["digest"](source) != "8782a560c0ce97414aa823c2ad8feef2f2f4eec552750352343cd069de6b93d2":
    raise ValueError("Synthetic event generator pin differs")
source = source.decode("utf-8")
start, end = source.index("module_path, roster_path"), source.index("raw = roster_path")
source = source[:start]+source[end:]
substitutions = (
    ('"blockSequence": int(slot["blockSequence"]),', '''"reviewOrder": int(slot["reviewOrder"]),
                      "slotOrigin": slot["slotOrigin"],
                      "canonicalBlockSequence": int(slot["blockSequence"]) if slot["blockSequence"] else None,'''),
    ('"schema": "BKL051_F06_DECLARED_PHYSICAL_EDGE_EVIDENCE_V1",', '"schema": evidence_schema, "rosterSha256": roster_pin,'),
    ('"F06_CLOCK_SLOT_BINDING",','"REVIEW_SLOT_BINDING",'),
    ('result={"schema":', '''refuse("spoofed_canonical_number_on_supplement", "REVIEW_SLOT_BINDING",
       lambda t,w: w["sessions"][0]["frames"][96].update(canonicalBlockSequence=17))
refuse("shifted_reconnection_review_order", "REVIEW_SLOT_BINDING",
       lambda t,w: w["sessions"][0]["frames"][120].update(reviewOrder=97))
refuse("mislabeled_provenance", "REVIEW_SLOT_BINDING",
       lambda t,w: w["sessions"][1]["frames"][96].update(slotOrigin="existing"))
refuse("roster_binding_altered", "REVIEW_EVIDENCE_BINDING",
       lambda t,w: w.update(rosterSha256="0"*64))
refuse("supplement_frames_missing", "REVIEW_SLOT_COUNT",
       lambda t,w: w["sessions"][1]["frames"].pop(96))
result={"schema":'''),
    ('BKL051_F06_EXPOSURE_EDGE_PREFLIGHT_TEST_V1','BKL051_F06_REVIEW_288_EDGE_TEST_V1'),
)
for old,new in substitutions:
    if source.count(old)!=1:
        raise ValueError("Fixture anchor differs")
    source=source.replace(old,new)
tool = SimpleNamespace(sha=module["digest"], validate=lambda *a, **kw: module["validate"](clock_path,*a,**kw))
exec(compile(source,str(legacy_test),"exec"),
     {"tool":tool,"roster_path":roster_path,"output":report,"evidence_schema":module["EVIDENCE_SCHEMA"],
      "roster_pin":module["ROSTER_PIN"]})