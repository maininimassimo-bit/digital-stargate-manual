from hashlib import sha256
from pathlib import Path
import json
import re
import sys

sys.path.insert(0, r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

base = Path(__file__).resolve().parent
sources = json.loads((base / "manifest.json").read_bytes())

def require(condition, detail):
    if not condition:
        raise ValueError(detail)

def normalized(text):
    return " ".join(text.split())

def unique(seq, needle):
    items = [s for s in seq if needle in s]
    require(len(items) == 1, (needle, len(items)))
    return items[0]

def phase(lines, start, end):
    first = lines.index(unique(lines, start))
    indices = [i for i, line in enumerate(lines[first+1:], first+1) if end in line]
    require(len(indices) == 1, (start, end, indices))
    return lines[first:indices[0]+1]

def param(lines, key):
    pat = re.compile(rf"\]\s+{re.escape(key)}\s*:\s*(.+)$")
    values = [m[1] for s in lines if (m:=pat.search(s))]
    require(len(values) == 1, (key, values))
    return values[0]

def analyze(lines, asn, root):
    cal_end = unique(lines, "*** CALACS complete ***")
    starts = [i for i, line in enumerate(lines)
              if f"Processing {asn}_pipeline_" in line and " with astrodrizzle Version " in line]
    require(len(starts) == 10, (asn, starts))
    record = []
    for index, finish in zip(starts, starts[1:] + [len(lines)]):
        run = lines[index:finish]
        marker = run[0]
        mode = re.search(r"_pipeline_(flt|flc)_asn\.fits with astrodrizzle Version (3\.11\.0)$", marker)
        require(mode is not None, marker)
        mode, version = mode.groups()
        require(index > lines.index(cal_end), marker)
        cr_start = run.index(unique(run, "Processing Step 'Driz_CR' started"))
        driz_start = run.index(unique(run, "Processing Step 'Final Drizzle' started"))
        require(cr_start < driz_start, marker)
        cr = run[cr_start:driz_start]
        driz = phase(run, "Processing Step 'Final Drizzle' started", "Processing Step 'Final Drizzle' finished")
        inputs = [f"{root}_{mode}.fits[sci,{chip}]" for chip in [1,2]]
        require(all(any(f"-Drizzle input: {name}" in s for s in driz) for name in inputs), marker)
        enabled = not any("Step 'Driz_CR' was turned off" in s for s in cr)
        record.append(dict(mode=mode, version=version, start=marker, drizCREnabled=enabled,
                           resetbits=param(run[:cr_start], "resetbits"), finalCrbit=param(driz, "crbit"),
                           exposureChips=inputs, cosmicRaySettings={
                               k:param(cr,k) for k in ("crbit","driz_cr","driz_cr_corr","driz_cr_ctegrow",
                                                      "driz_cr_grow","driz_cr_scale","driz_cr_snr","inmemory")
                           } if enabled else None))
    require(sum(r["drizCREnabled"] for r in record) == 6, asn)
    require([r["mode"] for r in record[-2:]] == ["flt","flc"], asn)
    require(all(r["drizCREnabled"] and r["resetbits"] == r["finalCrbit"] == "4096" and
                r["cosmicRaySettings"]["inmemory"] == "False" for r in record[-2:]), asn)
    return record

def lines_for(root):
    path = base / f"{root}_log.txt"
    plain = [normalized(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    with fits.open(base / f"{root}_trl.fits") as hdus:
        hdus.verify("exception")
        fits_rows = [normalized(str(x)) for x in hdus[1].data["TEXT_FILE"] if str(x).strip()]
    require(len(plain)==len(fits_rows), root)
    return plain, fits_rows

def main():
    for entry in sources:
        data = (base / entry["name"]).read_bytes()
        require(len(data) == entry["bytes"] and sha256(data).hexdigest() == entry["sha256"], entry)
    results = {}
    for asn,root in (("j9l9ab010","j9l9abyoq"),("j9l9ad010","j9l9ada9q")):
        txt, fit = lines_for(asn)
        result = analyze(txt, asn, root)
        require(analyze(fit, asn, root)==result, asn)
        logs = lines_for(root)
        summary = [[s for s in lines if "CALACS -- Version" in s] for lines in logs]
        require(summary[0]==summary[1] and len(summary[0])==1, root)
        results[asn] = dict(exposure=root, standaloneCalacsVersionLine=summary[0][0], subruns=result)
    report=dict(associations=results, logFormsAgreeOnExtractedEvidence=True, inputsVerified=len(sources),
                retrievedProductsWholeFileHashVerified=True, maskPixelsReproduced=False,
                drizzlepacRevision="8431c6b858b06e2fd1261f88d61869aee44ffbed", shortPhotometryQualified=False)
    print(json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True))

if __name__=="__main__":
    main()
