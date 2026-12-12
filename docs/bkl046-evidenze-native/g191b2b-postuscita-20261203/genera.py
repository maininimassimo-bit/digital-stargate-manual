"""Specialize the pinned post-exit archive and signature checks for G191B2B."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import zipfile


FREEZE = "b3bdd04db45750ffbbc532c9cd23786114c86132ba24508c18e7e4dba6b8a4d6"
EXIT = "46eb14007c8c6144b60e9bbe8ca2ac67538eba15e4b61147eeb3f962928352e2"
FIXTURE = "5206a2839be5afc607b29aba869646f9334db583a6952afa16c955048d7c4e19"
OPERATION = "BKL046_G191B2B_9661_DSG_SHARED_001"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Unverified source {path.name}")
    return raw.decode().replace("\r\n", "\n")


def one(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Unexpected source around {old}")
    return text.replace(old, new)


def block(text, start, end, replacement):
    a = text.index(start)
    b = text.index(end, a)
    return one(text, text[a:b], replacement)


def save(path, text):
    with path.open("xb") as file:
        file.write(text.encode())


def generate(freezer, signer, fixture, target):
    with zipfile.ZipFile(fixture) as archive:
        content = archive.read("manifest-scienza.json")
    if sha256(content).hexdigest() != FIXTURE:
        raise ValueError("Unverified fixture")
    entry = json.loads(content)
    spectral = entry["calspecPhotonWeightedMeanFlam"]
    expected = []
    for row in entry["cases"]:
        flux = row["longRate"] * entry["photflam"][1] / entry["encircledEnergy"]
        keys = ("mode","skyPixels","shortRate","longRate","ratioMinusOne")
        expected.append({k: row[k] for k in keys} | {
            "calspecRelativeDifference": {k:flux/v-1 for k,v in spectral.items()}
        })
    if len(expected) != 4:
        raise ValueError("Fixture case count")
    py = pinned(freezer, FREEZE)
    py = one(py, 'require(set(expected) == set(SCOPE),', (
        f'require(expected.get("inputManifestSha256") == "{FIXTURE}" and set(expected) == set(SCOPE),'
    ))
    py = one(py, 'schema="BKL046_SATURATION_NUMERICAL_SEAL_V1",',
                  'schema="BKL046_G191B2B_NUMERICAL_SEAL_V1",')
    py = one(py, "cases=32, checks=160, apertureRefusals=2", "cases=4")
    py = block(py, "    rows=result.get", "    require({item.name for item in num", (
        '    require(result.get("schema") == "BKL046_G191B2B_PJSR_APERTURE_RESULT_V1" and\n'
        '            result.get("fixtureSha256") == expected["inputManifestSha256"] and\n'
        '            isinstance(result.get("cases"), list) and len(result["cases"]) == 4,\n'
        '            "G191_FREEZE_INVENTORY")\n'
    ))
    py = one(py, '"cases": 32, "checks": 160', '"cases": 4')
    save(target / "freeze_outputs.py", py)

    js = pinned(signer, EXIT)
    js = one(js, "const mark='DSG_BKL046_CAL9560_TERMINAL_V1 ';", (
        "const mark='DSG_BKL046_G191B2B_TERMINAL_V1 ';\n"
        f"const operation='{OPERATION}';\nconst inputPin='{FIXTURE}';\n"
        "const expectedCases="+json.dumps(expected, separators=(",", ":"), allow_nan=False)+";"
    ))
    js = js.replace("BKL046_SATURATION_NUMERICAL_SEAL_V1", "BKL046_G191B2B_NUMERICAL_SEAL_V1")
    js = js.replace("BKL046_CAL9560_POSTEXIT_ENVELOPE_V1", "BKL046_G191B2B_POSTEXIT_ENVELOPE_V1")
    js = one(js, "cases:32,checks:160,apertureRefusals:2", "cases:4")
    js = one(js, "seal.cases===32&&seal.checks===160&&seal.apertureRefusals===2", "seal.cases===4")
    js = block(js, "  assert(result.schema===", "  return sha(archive);", '''  assert(context.operation===operation&&context.inputManifestSha256===inputPin&&
    result.schema==='BKL046_G191B2B_PJSR_APERTURE_RESULT_V1'&&result.fixtureSha256===inputPin&&
    Array.isArray(result.cases)&&result.cases.length===4,'G191_EXIT_ARCHIVE_INVENTORY');
  const keys=(got,want)=>got&&typeof got==='object'&&Object.keys(got).length===Object.keys(want).length&&
    Object.keys(want).every(key=>Object.hasOwn(got,key));
  const near=(got,want)=>Number.isFinite(got)&&Math.abs(got-want)<=1e-10*Math.max(1,Math.abs(want));
  assert.deepEqual(Object.keys(result).sort(),['cases','fixtureSha256','schema'],'G191_EXIT_TOP_FIELDS');
  for (const [i,row] of result.cases.entries()) {
    const want=expectedCases[i];
    assert(keys(row,want)&&row.mode===want.mode,'G191_EXIT_CASE_SCOPE');
    assert.deepEqual(row.skyPixels,want.skyPixels,'G191_EXIT_SKY');
    for (const name of ['shortRate','longRate','ratioMinusOne'])
      assert(near(row[name],want[name]),'G191_EXIT_NUMERIC');
    assert(keys(row.calspecRelativeDifference,want.calspecRelativeDifference),'G191_EXIT_CALSPEC_SET');
    for (const [name,value] of Object.entries(want.calspecRelativeDifference))
      assert(near(row.calspecRelativeDifference[name],value),'G191_EXIT_CALSPEC');
  }
''')
    save(target / "exit_receipt.cjs", js)


if __name__ == "__main__":
    generate(*(Path(argument) for argument in sys.argv[1:]))
