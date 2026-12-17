"""Read the pinned ESO log independently and require agreement with the complete graph."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shlex
import sys

log, graph, output = map(Path, sys.argv[1:])
raw = log.read_bytes()
base = json.loads(graph.read_bytes())
digest = hashlib.sha256(raw).hexdigest()
if digest != base["historicalLogSha256"]:
    raise ValueError("Historical log does not match the graph")
commands, rejection, resampling, timing = {}, {}, {}, {}
for number, line in enumerate(raw.decode().splitlines(), 1):
    entry = re.fullmatch(r"\[(MUSE\..+?)\.rblog\]\s+(.*)", line)
    if entry is None:
        continue
    stage, text = entry.groups()
    if re.match(r"(?:/opt/likwid/bin/likwid-pin -c 0-24 )?esorex --time ", text):
        argv = shlex.split(text)
        i = argv.index("esorex")
        launcher, cli = argv[:i], argv[i:]
        if stage in commands or cli[-1] != "sof":
            raise ValueError(f"Ambiguous invocation at line {number}")
        commands[stage] = {"logLine": number, "launcher": launcher, "argv": cli}
    elapsed = re.search(r"Recipe operation\(s\) took\s+([\d.eE+-]+) seconds to complete\.", text)
    if elapsed:
        if stage in timing or not 0 < float(elapsed[1]):
            raise ValueError(f"Ambiguous duration at line {number}")
        timing[stage] = dict(logLine=number, seconds=float(elapsed[1]))
    clip = re.search(r"Using (\w+) statistics \(([\d.]+) sigma level\) for cosmic-ray rejection", text)
    if clip:
        if stage in rejection:
            raise ValueError(f"Ambiguous rejection: {stage}")
        rejection[stage] = dict(logLine=number, statistic=clip[1], sigma=float(clip[2]))
    drizzle = re.search(r'Starting resampling, using method "(\w+)" \(pixfrac f=([\d.,]+), loop distance ld=(\d+)\)', text)
    if drizzle:
        if stage in resampling:
            raise ValueError(f"Ambiguous resampling: {stage}")
        resampling[stage] = dict(logLine=number, method=drizzle[1],
                                  fraction=list(map(float,drizzle[2].split(","))), ld=int(drizzle[3]))

if tuple(commands) != tuple(row["id"] for row in base["orderedStages"]):
    raise ValueError("Stage identities or order differ")
if timing.keys() != commands.keys():
    raise ValueError("Duration missing from historical log")
observed = Counter()
finish = {}
for row in base["orderedStages"]:
    stage = row["id"]
    cmd = commands[stage]
    parents = sorted({entry["producer"] for entry in row["sof"] if "producer" in entry})
    cmd["requiresStages"] = parents
    cmd["historicalTiming"] = timing[stage]
    finish[stage] = timing[stage]["seconds"] + max((finish[parent] for parent in parents), default=0.)
    rest = cmd["argv"][cmd["argv"].index("--check-sof-exist") + 1 : -1]
    if rest != [row.get("recipe"), *row.get("args", ())]:
        raise ValueError(f"Recipe or arguments differ: {stage}")
    if stage in rejection or stage in resampling:
        r, s = rejection[stage], resampling[stage]
        observed[(row["recipe"],r["statistic"],r["sigma"],s["method"],tuple(s["fraction"]),s["ld"])] += 1
        cmd["effectiveFromLog"] = {"cosmicRejection":r, "resampling":s}
if observed != Counter({
    ("muse_create_sky","median",15.,"drizzle",(.6,.6,.6),1):1,
    ("muse_scipost","median",15.,"drizzle",(.8,.8,.8),1):4,
    ("muse_exp_combine","median",10.,"drizzle",(.6,.6,.6),1):1,
}):
    raise ValueError("Effective parameters differ from the frozen historical settings")
report = dict(schema="BKL046_A826_HISTORICAL_RUNTIME_PARAMETERS_V1", logSha256=digest,
              graphSha256=hashlib.sha256(graph.read_bytes()).hexdigest(),
              exactHistoricalRuntime=False, nativeRecipeExecuted=False,
              historicalSerialSeconds=sum(entry["seconds"] for entry in timing.values()),
              idealDependencyBoundSeconds=max(finish.values()),
              timingScope="Historical recipe durations. Dependency-only bound ignores resources and scheduling overhead.",
              orderedCommands=[
                  dict(id=stage, **cmd) for stage,cmd in commands.items()])
with output.open("x", encoding="utf-8", newline="\n") as file:
    file.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
