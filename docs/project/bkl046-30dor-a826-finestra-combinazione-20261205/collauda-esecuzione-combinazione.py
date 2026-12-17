"""Exercise the guest sequence with an instrumented fake recipe process."""
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import sys
from unittest.mock import patch

work=Path(sys.argv[1])
spec=importlib.util.spec_from_file_location("combine_guest",work/"esegui-combinazioni-guest.py")
runner=importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
receipts={}
with tempfile.TemporaryDirectory(prefix="collaudo-guest-",dir=work) as folder:
    tmp=Path(folder)
    inputs=tmp/"inputs"
    inputs.mkdir()
    for case in runner.CASES:
        (inputs/f"{case}.sof").touch()

    def scenario(key,fail=None):
        calls=[]
        result=tmp/key

        def execute(cmd,*,cwd,env,stdout,stderr):
            case=cwd.name
            calls.append(case)
            if (cmd[0]!=str(runner.ESOREX) or list(cmd[5:-1])!=runner.OPTIONS
                    or cmd[-1]!=str(inputs/f"{case}.sof") or env["OMP_NUM_THREADS"]!="2"
                    or "MUSE_COLLAPSE_PIXTABLE" in env):
                raise ValueError(f"{case}: recipe arguments or environment differ")
            if case=="without1" and fail=="exit":
                return SimpleNamespace(returncode=7)
            order=runner.CASES[case]
            recorded=order[::-1] if case=="without1" and fail=="order" else order
            lines=[f'Loading pixel table "/mnt/dsg-a826-combine/inputs/pose-{i:02}.fits" (image format)'
                   for i in recorded]
            lines.extend([f"{len(order)} tables to be weighted using EXPTIME.",
                          'Starting resampling, using method "drizzle" (pixfrac f=0.600,0.600,0.600, loop distance ld=1)',
                          "Using median statistics (10.000 sigma level) for cosmic-ray rejection"])
            stdout.write(("\n".join(lines)+"\n").encode())
            for leaf in runner.PRODUCTS:
                if case=="without1" and fail=="missing" and leaf=="PIXTABLE_COMBINED.fits":
                    continue
                (cwd/leaf).write_bytes(b" "*2880)
            return SimpleNamespace(returncode=0)

        error=None
        with patch.object(runner.subprocess,"run",side_effect=execute):
            try:
                runner.run_cases(inputs,result,{"fixture":True},"0"*64)
            except (ValueError,RuntimeError) as exc:
                error=str(exc)
        note=result/"riscontro-combinazione.json"
        if fail:
            needles={"exit":"exited 7","order":"ordered tables","missing":"unexpected FITS output"}
            if calls!=["all","without1"] or note.exists() or not error or needles[fail] not in error:
                raise ValueError(f"{key}: stop behavior did not verify: {calls} {error}")
            receipts[key]={"started":calls,"completionReceiptAbsent":True}
        else:
            if calls!=list(runner.CASES) or error:
                raise ValueError(f"Sequential invocation differs: {error}")
            proof=json.loads(note.read_bytes())
            if (len(proof["cases"])!=5 or proof["scientificEquivalenceVerified"]
                    or proof["guestReadbackReceiptSha256"]!="0"*64):
                raise ValueError("Completion receipt differs")
            receipts[key]={"started":calls,"completionReceiptVerified":True}

    scenario("complete")
    scenario("nonzero",fail="exit")
    scenario("swappedTables",fail="order")
    scenario("partialProducts",fail="missing")
with (work/"collaudo-esecuzione-combinazione.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump({"scope":"simulated process handoff, log and output framing","cases":receipts,
               "realMUSEExecuted":False},out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(receipts))