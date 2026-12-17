from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parent
raw = (root / "banco-originale.cjs").read_bytes()
assert sha256(raw).hexdigest() == "9674456e7777379c8a84c5eed3ccb6e8936a3664d620f5151c41690170000c7b"
start = raw.decode("utf-8").split("async function test(mode) {")[0]
start = start.replace("5823caca7445efaff4475b40991f313296e6448dbA28ac29b3d444e15404bea7",
                      "baf39b4ed836641f29482d3a213be03e24da577a1098fc7a56d1789871d7411e")
begin = start.index("const fixtureGuardian =")
end = start.index("const lockProbe =", begin)
start = start[:begin] + """const fixtureGuardian = pyLoad + '\\n' + [
    'import builtins',
    'candidate,pin,scratch,operation,mode=sys.argv[1:]',
    'state=pathlib.Path(scratch).resolve(strict=True)',
    'assert state.name=="state" and state.parent.name.startswith("DSG-protocol-") and state.drive=="O:"',
    'module=load(candidate,pin)',
    'if mode=="response-lost":',
    ' def result(value, *, flush):',
    '  if json.loads(value).get("status")=="LEASE_RELEASED":',
    '   raise BrokenPipeError("FIXTURE_RELEASE_ACK_DROPPED")',
    '  builtins.print(value,flush=flush)',
    ' module.print=result',
    'if mode=="disposition-failed":',
    ' def refuse(self,handle):raise OSError("FIXTURE_ACTIVE_DISPOSITION_FAILED")',
    ' module.WindowsFiles.delete_on_close=refuse',
    'raise SystemExit(module.serve("BKL-051",operation,state,share_launch_custody=True))',
].join('\\n');

""" + start[end:]
(root / "banco.cjs").write_bytes((start + (root / "banco-estensione.cjs.txt").read_text(encoding="utf-8-sig")).encode("utf-8"))
