"""Build the isolated combined Qt/SCM bench from separately retained, pinned inputs."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

R3 = Path("O:/BKL046-MARS-ZTF-V9-Vincolo-Interattivo-SCM-20261208-r3")
R3_PIN = "4b6b3eeafd3c3e2cac1c53b06a55f2e1b7148cc3550e5c120eb45813640a8e62"
BRIDGE = Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207")
BRIDGE_PIN = "ee2792a831a099b284217baa3d0d9a1f354ae7805142e6010bf7cec02dcd4eea"
EXTRAS_PIN = "0b0d05bba163a7290ae670b759ee9c8456f38f5c1ba52635132bd73721d1fed5"
GUARDIAN = Path("U:/coordinatore-r4-bkl046/BKL046-MARS-ZTF-V9-Orientamento-R4-Installato-20261208/coordinator.py")
GUARDIAN_PIN = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,80}")


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin, size=None):
    raw = path.read_bytes()
    if digest(raw) != pin or size is not None and len(raw) != size:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def select(manifest, prefix, members, label):
    selected = {}
    for entry in manifest["files"]:
        member = Path(entry["file"])
        if not member.parts or member.parts[0] != "probe":
            continue
        if len(member.parts) != 2 or not NAME.fullmatch(member.name):
            raise ValueError(f"MEMBER_PATH: {member}")
        if member.name.casefold() in selected:
            raise ValueError(f"DUPLICATE_MEMBER: {member}")
        selected[member.name.casefold()] = (member.name, read(prefix / member, entry["sha256"], entry["bytes"]), label)
    if members is not None and len(selected) != members:
        raise ValueError(f"MEMBER_COUNT: {label}")
    return selected


def main(output):
    if (output.drive != "O:" or not output.is_absolute() or
            not re.fullmatch(r"BKL046-R3-QtBench-[a-f0-9]{24}", output.name) or output.parent != Path("O:/")):
        raise ValueError("OUTPUT_FIXTURE_SCOPE")
    previous = json.loads(read(BRIDGE / "manifest.json", BRIDGE_PIN))
    assert not previous["nativeAdmission"]
    reviewed = json.loads(read(R3 / "manifest-scm.json", R3_PIN))
    files = select(previous, BRIDGE, None, "historical fixture")
    files.update(select(reviewed, R3, 58, "reviewed R3"))
    extras = json.loads(read(Path(__file__).with_name("sorgenti.json"), EXTRAS_PIN))
    for row in extras:
        name = row["name"]
        source = Path(row["source"])
        if not NAME.fullmatch(name) or source.name != name or name.casefold() in files:
            raise ValueError(f"EXTRA_COLLISION: {name}")
        files[name.casefold()] = (name, read(source, row["sha256"], row["bytes"]), row["group"])
    files["coordinator-fixture.py"] = ("coordinator-fixture.py", read(GUARDIAN, GUARDIAN_PIN), "isolated R4")
    output.mkdir()
    manifest = []
    for name, raw, origin in sorted(files.values(), key=lambda item: item[0].casefold()):
        with (output / name).open("xb") as writer:
            writer.write(raw)
        manifest.append(dict(file=name, sha256=digest(raw), bytes=len(raw), origin=origin))
    result = dict(schema="BKL046_ZTF_R3_COMBINED_REPLICA_STAGE_V1", inputs=dict(
        reviewedR3=R3_PIN, historicalFixture=BRIDGE_PIN, extras=EXTRAS_PIN, guardian=GUARDIAN_PIN),
        files=manifest, serviceInstalled=False, guiStarted=False, nativeAdmission=False, pixInsightStarted=False)
    with (output / "manifest.json").open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, indent=2, sort_keys=True)
        writer.write("\n")
    print(json.dumps(dict(files=len(files), reviewed=sum(row["origin"]=="reviewed R3" for row in manifest))))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
