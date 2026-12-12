from hashlib import sha256
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

base,module,test,output=map(Path,sys.argv[1:])
bridge=SimpleNamespace(**runpy.run_path(str(module))["build"]())
raw=test.read_bytes()
assert sha256(raw).hexdigest()=="7e62ada14a0cceabaf7aa33840e5b3a639f98e12da6d42e5599d37ca73e3b1c2"
text=raw.decode()
start=text.index("base, tool_path")
end=text.index("def prior_fixture",start)
text=text[:start]+text[end:]
for old,new in (
    ('    assert sep\n    exec(compile(code,', '''    assert sep
    if pin == clock_pin:
        before=b'"blockSequence": int(slot["blockSequence"]),'
        assert code.count(before)==1
        code=code.replace(before,b'"reviewOrder": int(slot["reviewOrder"]), "slotOrigin": slot["slotOrigin"], "canonicalBlockSequence": int(slot["blockSequence"]) if slot["blockSequence"] else None,')
    exec(compile(code,'''),
    ("BKL051-F06-fascicolo-acquisizione-695A-M-20261204/sequenza-240-pose.csv",
     "BKL051-F06-quartetto-con-riconnessione-preservata-20261205/candidata.csv"),
    ('result["checkedFrames"] == 240','result["checkedFrames"] == 288'),
    ('"remain": 220','"remain": 268'),
    ('report = {"schema":', '''refuse("forged supplement canonical number", "F06_TRIGGER_BRIDGE_SLOT",
       lambda t,w:w["sessions"][0]["frames"][96].update(canonicalBlockSequence=17))
refuse("base sequence substituted for review order", "F06_TRIGGER_BRIDGE_SLOT",
       lambda t,w:w["sessions"][0]["frames"][120].update(reviewOrder=97))
report = {"schema":'''),
    ('BKL051_F06_CALIBRATED_TRIGGER_BRIDGE_TEST_V1','BKL051_F06_CALIBRATED_TRIGGER_BRIDGE_TEST_REVIEW_288_V1'),
):
    assert text.count(old)==1,old
    text=text.replace(old,new)
exec(compile(text,str(test),"exec"),{"base":base,"bridge":bridge,"output":output})