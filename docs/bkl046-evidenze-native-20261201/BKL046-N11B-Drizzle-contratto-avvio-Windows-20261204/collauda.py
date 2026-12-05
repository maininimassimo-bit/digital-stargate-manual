from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile




HERE = Path(__file__).resolve().parent
BASE = HERE.parent
SOURCE = BASE/"BKL046-N11B-Drizzle-console-visibile-20261204"
MANIFEST = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/MANIFEST-R4.json")
DOC = Path("C:/Program Files/PixInsight/doc/docs/CommandLineInterface/CommandLineInterface.html")
DOC_SHA = "e4e95c6882dcc6adc7420098c8568afe95647984213aabc5449d2eb0f8464b39"
PREP_SHA = "21097d5793f7c489623c39793b0e5826463013a19b5ba3e51f9ab0eee686c471"
PJSR_SHA = "f83f6100e4450e2536b592799bf041141afc223e46f9172224d44bae600829b8"


def pin(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def main():
    report = Path(sys.argv[1])
    doc = pin(DOC, DOC_SHA).decode()
    for flag in ("--new", "--automation-mode", "--no-startup-scripts", "--no-focus-stealing","--run"):
        if flag not in doc:
            raise ValueError(f"Command undocumented: {flag}")
    pin(SOURCE/"cattura.js", PJSR_SHA)
    pin(SOURCE/"prepara.py", PREP_SHA)
    compose = runpy.run_path(str(HERE/"contratto.py"))["command"]
    prep = runpy.run_path(str(SOURCE/"prepara.py"))
    libs = prep["load"](Path("O:/BKL046-ACS-WFC-runtime-7.2.0"))
    _, _, (_, q, _, _) = libs
    rejected = {}

    def refuse(label, reason, action):
        try:
            action()
        except ValueError as exc:
            if str(exc) != reason:
                raise
            rejected[label] = reason
        else:
            raise ValueError(f"Unexpected acceptance: {label}")

    with tempfile.TemporaryDirectory(prefix="N11B command test ", dir="O:/") as folder:
        replica = Path(folder)/"replica"
        replica.mkdir()
        _, plan, records, frame, _ = prep["fixture"](replica, MANIFEST, libs)

        def prepare(leaf):
            stage = Path(folder)/leaf
            stage.mkdir()
            _, catalog = prep["prepare"](stage, MANIFEST, prep["CANONICAL"]/"state", libs,
                                          test_only=False, activation=plan["activation"])
            return stage, q["digest"](catalog)

        stage, stage_pin = prepare("con spazi")
        argv = compose(stage, records, frame, stage_pin, libs)
        expected = ("-n","--automation-mode","--no-focus-stealing","--no-startup-scripts","--run="+str(stage/"entry.js"))
        if argv[1:] != expected or str(stage) not in argv[-1]:
            raise ValueError("Wrong launch vector")
        witness = subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-c",
             "import json,sys; print(json.dumps(sys.argv[1:]))", *argv[1:]],
            check=True, capture_output=True, timeout=10, text=True, close_fds=True,
        )
        if json.loads(witness.stdout) != list(expected):
            raise ValueError("Windows child argv mismatch")
        if compose(stage, records, frame, stage_pin, libs) != argv:
            raise ValueError("Repeated readback differed")

        refuse("differentOperation","N11B_R4_FRAME",
               lambda: compose(stage, records, dict(frame,operation="BKL046_MARS"), stage_pin, libs))
        refuse("differentAcquired","N11B_ACTIVE_ACQUIRED_DIFFER",
               lambda: compose(stage, (records[0], records[1]+b" ", records[2]), frame, stage_pin, libs))
        refuse("differentStagePin","N11B_STAGE_PIN",
               lambda: compose(stage, records, frame, "a"*64, libs))
        refuse("replicaContainsTicket","N11B_LAUNCH_PREMATURE_OUTPUT",
               lambda: compose(replica, records, frame, stage_pin, libs))
        comma, pin_comma = prepare("nome,con virgola")
        refuse("argumentSeparatorInPath","N11B_LAUNCH_PATH",
               lambda: compose(comma, records, frame, pin_comma, libs))
        entry = stage/"entry.js"
        original = entry.read_bytes()
        entry.write_bytes(original+b" ")
        refuse("changedEntry","N11B_LAUNCH_ENTRY_PIN",lambda: compose(stage, records, frame, stage_pin, libs))
        entry.write_bytes(original)
        (stage/"plan.json").write_bytes((stage/"plan.json").read_bytes()+b" ")
        refuse("changedPlan","N11B_LAUNCH_PLAN_PIN",lambda: compose(stage, records, frame, stage_pin, libs))
        (stage/"receipt.json").write_bytes(b"{}")
        refuse("preexistingReceipt","N11B_LAUNCH_PREMATURE_OUTPUT",
               lambda: compose(stage, records, frame, stage_pin, libs))
    result = dict(schema="BKL046_N11B_WINDOWS_ARGV_REPLICA_V1",installedDocumentationSha256=DOC_SHA,
                  preparerSha256=PREP_SHA,pjsrTemplateSha256=PJSR_SHA,
                  binaryReadbackSha256=libs[2][0]["PIXINSIGHT_SHA"],flags=list(expected[:-1]),
                  stageScriptArgument="--run=<absolute stage entry.js>",windowsArgumentRoundTrip=True,
                  refuses=rejected,canonicalAdmission=False,actualPixInsightLaunches=0,
                  nativeExecutions=0,scientificClosures=0)
    with report.open("x", encoding="utf-8",newline="\n") as file:
        json.dump(result,file,sort_keys=True,indent=2)
        file.write("\n")
    print(json.dumps(dict(arguments=True,refusals=len(rejected),native=0)))


if __name__ == "__main__":
    main()