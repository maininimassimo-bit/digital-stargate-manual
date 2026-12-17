"""Reduce raw debugger traces to replay-stable, explicitly scoped observations."""
import json
from pathlib import Path
import sys


def main(raw, output):
    report = json.loads(raw.read_bytes())
    if report["schema"] != "BKL046_R18_RESTRICTED_STARTUP_DEBUG_EVENTS_V1" or report["productionQualified"]:
        raise ValueError("Unexpected debugger trace scope")
    wanted = [(profile, image) for profile in ("control", "restricted") for image in ("systemCmd", "privatePython")]
    if [(row["profile"], row["image"]) for row in report["cases"]] != wanted:
        raise ValueError("Missing or repeated fixture case")
    stable = []
    for row in report["cases"]:
        plain, debug = row["plain"], row["debug"]
        status = plain["exitCode"]
        if not plain["restrictedListVerified"] or not debug["created"] or status != debug["exitCode"]:
            raise ValueError("Debugger and plain exits differ")
        events = debug["events"]
        modules = [event for event in events if event["kind"] in {"create", "load"}]
        breakpoint = any(event["kind"] == "exception" and event["code"] == "0x80000003" for event in events)
        if not events or events[-1] != dict(kind="exit", code=f"0x{status:08X}"):
            raise ValueError("Terminal event differs")
        if row["profile"] == "restricted":
            if [x["name"] for x in modules[1:]] != ["ntdll.dll", "kernel32.dll", "kernelbase.dll"] \
                    or len(modules) != 4 or breakpoint or status != 0xC0000142:
                raise ValueError("Restricted observation differs")
        elif status != 37 or not breakpoint:
            raise ValueError("Control did not reach user-code fixture")
        stable.append(dict(profile=row["profile"], image=row["image"], exitHex=f"0x{status:08X}",
                           initialBreakpointObserved=breakpoint,
                           restrictedModuleEvents=modules if row["profile"] == "restricted" else None,
                           apphelpObserved=any(x["name"] == "apphelp.dll" for x in modules),
                           pythonRuntimeObserved=any(x["name"] == "python312.dll" for x in modules)))
    data = dict(schema="BKL046_R18_RESTRICTED_STARTUP_DEBUG_CANONICAL_V1",
                protocolSha256=report["protocolSha256"], cases=stable, eventSequenceStableForRestricted=True,
                rawControlMultiplicityExcluded=True, rootCauseQualified=False,
                productionQualified=False, nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(data, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
