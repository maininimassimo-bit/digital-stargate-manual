import json
import os
from pathlib import Path
import runpy
import sys

module = runpy.run_path(sys.argv[1])
leaves = module["slot_leaves"]
argv = module["build_argv"]
installation = Path(r"C:\Program Files\PixInsight")
profile = Path(os.environ["APPDATA"]) / "Pleiades"
exe = installation / "bin" / "PixInsight.exe"
assert exe.is_file() and (profile / "core-001-pxi.settings").is_file()
startup = r"O:\BKL046-collaudo\script PJSR.js"
assert argv(exe, startup, 221) == (str(exe), "--new=221", "--automation-mode",
    "--no-startup-scripts", "--no-focus-stealing", "--run=" + startup)
assert leaves(2)[1] == "filters-002-pxi.xspd"
assert leaves(256)[2] == "white-references-256-pxi.xspd"
invalid = [(exe,startup,s) for s in (1,257,True)] + [
    (exe,"bad.js",221), (exe,r"O:\bad,script.js",221),
    (exe,r"O:\bad\..\script.js",221), (exe,r"\\server\share\a.js",221),
    (exe.with_name("another.exe"),startup,221),
]
for arguments in invalid:
    try:
        argv(*arguments)
    except ValueError:
        pass
    else:
        raise AssertionError(arguments)
unused = [name for name in leaves(221) if not os.path.lexists(profile/name)]
assert len(unused) == 3
print(json.dumps({"invalidArgvRejected":len(invalid),"slot":221,"observedAbsent":unused,
    "observationOnly":True,"pixInsightStarted":False,"admissionRequested":False}))
