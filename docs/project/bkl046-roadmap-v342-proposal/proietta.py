from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def run(root, *args):
    subprocess.run(["node", ".github/scripts/generate-roadmap.mjs", *args], cwd=root, check=True)


def item(doc, group, id_):
    group_rows = doc[group]
    rows = (x for stream in group_rows for x in stream["items"]) if group != "milestones" else iter(group_rows)
    matching = [x for x in rows if x["id"] == id_]
    need(len(matching) == 1, id_)
    return matching[0]


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def main(root, proposal_file, result_path):
    source = root / ".github/roadmap/roadmap-source.json"
    generated = root / "docs/data/roadmap.json"
    proposal = json.loads(proposal_file.read_bytes())
    before = json.loads(source.read_bytes())
    serialized = source.read_bytes().decode("utf-8")
    initial_sha = sha(generated)
    need(initial_sha == proposal["baselineProjectionSha256"], "Baseline projection")
    run(root, "--check")
    baseline = json.loads(generated.read_bytes())
    proposed = deepcopy(before)
    pivot = item(proposed, "streams", "BKL-046")
    milestone = item(proposed, "milestones", "M-BKL046-REOPENING-20261013")
    need(pivot["status"] == milestone["status"] == "active" and milestone["itemRef"] == "BKL-046", "Scope")
    replacements = (
        (before["updatedAt"], proposal["updatedAt"]),
        (pivot["note"], proposal["note"] + " Historical baseline: " + pivot["note"]),
        (milestone["description"], proposal["milestoneDescription"] + " " + milestone["description"]),
    )
    labels = ("updatedAt", "note", "description")
    for label, (old, new) in zip(labels, replacements, strict=True):
        prefix = json.dumps(label) + ": "
        prior = prefix + json.dumps(old, ensure_ascii=False)
        need(serialized.count(prior) == 1, "Exact isolated field " + label)
        serialized = serialized.replace(prior, prefix + json.dumps(new, ensure_ascii=False))
    proposed["updatedAt"], pivot["note"], milestone["description"] = (row[1] for row in replacements)
    need(json.loads(serialized) == proposed, "Unexpected source changes")
    source.write_bytes(serialized.encode("utf-8"))
    run(root, "--write")
    run(root, "--check")
    after = json.loads(generated.read_bytes())
    changes = {key for key, value in after.items() if baseline.get(key) != value}
    need(changes == {"updatedAt", "sourceDigest", "waves", "milestones"}, "Generated changes")
    before_items = {row["id"]:row for wave in baseline["waves"] for row in wave["items"]}
    after_items = {row["id"]:row for wave in after["waves"] for row in wave["items"]}
    need(before_items.keys() == after_items.keys(), "Roadmap item roster")
    need({key for key in before_items if before_items[key] != after_items[key]} == {"BKL-046"}, "Only BKL-046")
    for section in ("currentPackage", "nextMilestone", "target", "summary", "evidenceSummary"):
        need(after[section] == baseline[section], section)
    need(after_items["BKL-046"]["status"] == before_items["BKL-046"]["status"], "BKL-046 status")
    old_milestones = {row["id"]:row for row in baseline["milestones"]}
    new_milestones = {row["id"]:row for row in after["milestones"]}
    need(old_milestones.keys() == new_milestones.keys() and
         {key for key in old_milestones if old_milestones[key] != new_milestones[key]} ==
         {"M-BKL046-REOPENING-20261013"}, "Only current BKL-046 milestone text")
    value = dict(schema="BKL046_ROADMAP_V342_PROPOSAL_VALIDATION_V1", baseline=initial_sha,
                 proposed=sha(generated), source=sha(source), updatedAt=after["updatedAt"],
                 status=dict(BKL046=after_items["BKL-046"]["status"],BKL051=after_items["BKL-051"]["status"]),
                 historicalMilestonePreserved=True, canonicalGeneratorCheckPassed=True,
                 deployed=False)
    with result_path.open("x", encoding="utf-8") as file:
        json.dump(value, file, indent=2, sort_keys=True)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
