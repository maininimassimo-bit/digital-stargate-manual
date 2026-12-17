"""Specialize the pinned CAL-9560 storage for the G191B2B numerical protocol."""
from hashlib import sha256
from pathlib import Path
import sys


OLD_SHA256 = "2d509ad23845841cd1a7a3305f40d6d2e836d3b677b386611c881ec61925ccc9"
FIXTURE = "5206a2839be5afc607b29aba869646f9334db583a6952afa16c955048d7c4e19"

INPUTS = r'''  assert(fixture.schema==="BKL046_G191B2B_9661_PJSR_APERTURE_FIXTURE_V1"&&
    Array.isArray(fixture.cases)&&fixture.cases.length===4,"G191_STORAGE_FIXTURE");
  const sources=new Map();
  for (const channel of ["short","long","masks"]) {
    const tiles=fixture.channelFields[channel];
    assert(Array.isArray(tiles)&&tiles.length===4,"G191_STORAGE_TILE_COUNT");
    for (const [i,entry] of tiles.entries()) {
      assert(entry.name==="g191b2b-"+channel+"-"+i+".f32"&&hex.test(entry.sha256),"G191_STORAGE_PLANE_ID");
      sources.set(entry.name,entry.sha256);
    }
  }
'''

REPORT = r'''  function validateReport(report) {
    const fields=(value,keys)=>value&&typeof value==="object"&&!Array.isArray(value)&&
      Object.keys(value).length===keys.length&&keys.every(key=>Object.hasOwn(value,key));
    const check=(got,want)=>Number.isFinite(got)&&Number.isFinite(want)&&
      Math.abs(got-want)<=1e-10*Math.max(1,Math.abs(want));
    assert(fields(report,["schema","fixtureSha256","cases"])&&report.schema===schema&&
      report.fixtureSha256===manifestPin&&Array.isArray(report.cases)&&report.cases.length===4,
      "G191_STORAGE_INVENTORY");
    for (const [i,actual] of report.cases.entries()) {
      const expected=fixture.cases[i];
      assert(fields(actual,["mode","skyPixels","shortRate","longRate","ratioMinusOne","calspecRelativeDifference"]),
        "G191_STORAGE_CASE_FIELDS");
      assert.equal(actual.mode,expected.mode,"G191_STORAGE_MODE");
      assert.deepEqual(actual.skyPixels,expected.skyPixels,"G191_STORAGE_SKY");
      for (const name of ["shortRate","longRate","ratioMinusOne"])
        assert(check(actual[name],expected[name]),"G191_STORAGE_NUMERIC");
      const spectra=fixture.calspecPhotonWeightedMeanFlam;
      assert(fields(actual.calspecRelativeDifference,Object.keys(spectra)),"G191_STORAGE_CALSPEC_SET");
      const flux=expected.longRate*fixture.photflam[1]/fixture.encircledEnergy;
      for (const [name,reference] of Object.entries(spectra))
        assert(check(actual.calspecRelativeDifference[name],flux/reference-1),"G191_STORAGE_CALSPEC");
    }
  }

'''


def block(code, start, end, new):
    if code.count(start) != 1 or code.count(end) != 1:
        raise ValueError(f"Different source around {start}")
    a = code.index(start)
    b = code.index(end, a)
    return code[:a] + new + code[b:]


def generate(original, output):
    raw = original.read_bytes()
    if sha256(raw).hexdigest() != OLD_SHA256:
        raise ValueError("Unpinned storage")
    code = raw.decode().replace("\r\n", "\n")
    code = block(code, "const manifestPin=", "const digest=", (
        f'const manifestPin="{FIXTURE}";\n'
        'const schema="BKL046_G191B2B_PJSR_APERTURE_RESULT_V1";\n'
    ))
    code = block(code, "  assert.equal(fixture.scenarios", "  const box=", INPUTS)
    code = block(code, "  function validateReport", "  return {\n    beginExclusive", REPORT)
    for before, after in (
        ('schema:"BKL046_SATURATION_NUMERICAL_SEAL_V1"', 'schema:"BKL046_G191B2B_NUMERICAL_SEAL_V1"'),
        ("cases:32,checks:160,apertureRefusals:2", "cases:4"),
    ):
        if code.count(before) != 1:
            raise ValueError("Seal scope changed")
        code = code.replace(before, after)
    with output.open("xb") as stream:
        stream.write(code.encode())


if __name__ == "__main__":
    generate(*(Path(argument) for argument in sys.argv[1:]))
