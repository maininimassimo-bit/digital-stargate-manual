import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

parser = argparse.ArgumentParser()
parser.add_argument("--numpy-path", type=Path)
parser.add_argument("--verify-upstream", action="store_true")
args = parser.parse_args()
if args.numpy_path:
    sys.path.insert(0, str(args.numpy_path.resolve()))
import numpy as np

here = Path(__file__).parent
protocol_name = "Protocollo-GaiaXPy-campionamento-contratti-v1.json"
study_name = "Studio-GaiaXPy-campionamento-contratti-v1.json"
commit = "349e9a435d81de50b4c09bc4afb14548acc2c9ac"
base_url = f"https://raw.githubusercontent.com/gaia-dpci/GaiaXPy/{commit}/"


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def check_upstream(url, raw):
    if args.verify_upstream:
        request = Request(url, headers={"User-Agent": "DigitalStarGate/BKL046"})
        with urlopen(request, timeout=30) as reply:
            downloaded = reply.read(len(raw)+1)
        if downloaded != raw:
            raise ValueError(f"Upstream differs: {url}")


protocol = json.loads(read(here / protocol_name, "2ce8e5d69c05c92b9cf734a43629a9e4d48f2ce8472cc25d23e1f77cdcb75edc"))
expected = json.loads(read(here / study_name, "df784e2a3a69d1d0284fd9b5b3aebfa8f94a5db517386ec534d03707016c1d93"))
license_text = read(here / "upstream/LICENSE", "33cb0b94c146fadf81b83beb1e67d7aa7944bc77ecdd5aa911ee1d94e1817e77")
check_upstream(base_url + "LICENSE", license_text)
if protocol["commit"] != commit or len(protocol["sources"]) != 3:
    raise ValueError("Unexpected published protocol")
source_hashes = {}
for key, item in protocol["sources"].items():
    url = base_url + f"src/gaiaxpy/spectrum/{key}.py"
    if item["url"] != url:
        raise ValueError("Unpinned upstream URL")
    raw = read(here / "upstream" / item["file"], item["sha256"])
    check_upstream(url, raw)
    source_hashes[key] = sha256(raw).hexdigest()

runner = here / "studio-originale.py"
raw = read(runner, "eacf95d125ed7f06a86742da6b597469dbcd8a8fb98db068f318bdf7c896c888")
code = raw.decode()
start = code.index("tree=ast.parse(")
end = code.index("write('Manifest-prove-")
captured = {}


def write(name, data):
    if name != study_name or captured:
        raise ValueError("Unexpected original runner output")
    captured[name] = data


env = {"ast": ast, "np": np, "D": here/"upstream", "sources": protocol["sources"], "write": write}
exec(compile(code[start:end], str(runner), "exec"), env)
actual = captured[study_name]
if actual == expected:
    parity = "EXACT_JSON_VALUES"
else:
    raise ValueError("Historical result did not reproduce exactly")
# Independent controls on the historical synthetic witness.
source = np.asarray(actual["sourceMergeCovariance"])
conditional = np.asarray(actual["conditionalLinearPropagationCovariance"])
sigma2 = np.asarray(actual["sourceMarginalErrorsSquared"])
rtol, atol = protocol["tolerance"]["rtol"], protocol["tolerance"]["atol"]
np.testing.assert_allclose(conditional, conditional.T, rtol=rtol, atol=atol)
np.testing.assert_allclose(conditional.diagonal(), sigma2, rtol=rtol, atol=atol)
asymmetry = float(np.max(np.abs(source-source.T)))
diagonal_error = float(np.max(np.abs(source.diagonal()-sigma2)))
if not (asymmetry > atol and diagonal_error > atol):
    raise ValueError("The archived asymmetry witness did not reproduce")
if actual["realCatalogPropagationTested"] or actual["scientificAdmission"] or actual["nativeCallsAdded"]:
    raise ValueError("Evidence scope differs")
print(json.dumps({
    "schema": "BKL046_GAIAXPY_SYNTHETIC_CONTRACT_REPLAY_V1",
    "sourceCommit": commit, "sourceHashes": source_hashes, "replay": parity,
    "numpyVersion": np.__version__, "maxAsymmetry": asymmetry, "maxDiagonalError": diagonal_error,
    "transferredHistoricalReportOrdinals": [673, 682], "realCatalogueUsed": False,
    "scientificClosures": 0, "nativeCalls": 0,
}, indent=2, sort_keys=True))
