"""Instrument the pinned restricted-token matrix with the documented SID candidates."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Frozen instrumentation boundary differs")
    return source.replace(old, new)


def main(output):
    root = Path(__file__).parent
    authority = "2febbb54c9ee0997507e9524bbb4824b85014b5965fcc9e28b3a431aef46f6b2"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    prior = Path("O:/BKL046-R18-R2-Diagnosi-Restrizione-Scrittura-20261209")
    prior_record = json.loads(pinned(prior / "riscontro.json", plan["matrixReceipt"]))
    script = prior / "diagnostica.py"
    source = pinned(script, plan["matrixSource"]).decode()
    source = once(source, "c60205c30935ff158471e9dfe17b1a23e5554f72f7c80185cd5bcb87b6f539a8", authority)
    source = once(source, '    names = {role, "S-1-1-0", "S-1-5-32-545"}',
                  '    names = {role, "S-1-1-0", "S-1-5-32-545"}\n'
                  '    with api["base_token"](8) as marker_token:\n'
                  '        logons = [sid for sid, attrs in scope["sids"](marker_token,2).items()'
                  ' if attrs & 0xC0000000 == 0xC0000000]\n'
                  '    if len(logons) != 1 or not logons[0].startswith("S-1-5-5-"):\n'
                  '        raise ValueError("Existing logon SID unavailable")')
    source = once(source, '            required = names if mode["roleList"] else set()',
                  '            more = set(mode["extraSids"])\n'
                  '            if mode.get("includeLogon"):\n'
                  '                more.add(logons[0])\n'
                  '            required = names | more if mode["roleList"] else set()')
    source = once(source, '        strict, writes, baseline = records\n',
                  '        strict, *candidates, baseline = records\n')
    source = once(source, '        for record in (strict, writes):',
                  '        for record in (strict, *candidates):')
    source = once(source, '        if strict["grantedModificationChecks"]:',
                  '        if any(record["namespace"] != strict["namespace"] for record in candidates):\n'
                  '            raise ValueError("Candidate profile changed the scratch namespace checks")\n'
                  '        if strict["grantedModificationChecks"]:')
    scope = dict(__file__=str(root / script.name), __name__="system_sid_matrix")
    exec(compile(source, str(script), "exec"), scope)
    scope["main"](output)
    result = json.loads(output.read_bytes())
    if result["schema"] != plan["schema"] or result["productionQualified"] or result["scratchProbeCreations"]:
        raise ValueError("Unexpected matrix scope")
    strict = next(row for row in result["modes"] if row["profile"] == "restrictedBaseline")
    previous = next(row for row in prior_record["modes"] if row["profile"] == "restrictedAllAccess")
    for key in ("cases", "namespace", "grantedModificationChecks"):
        if strict[key] != previous[key]:
            raise ValueError("Prior strict baseline did not reproduce")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
