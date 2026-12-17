"""Check shared-sample changes against every affected historical selector."""
from collections import Counter, defaultdict
from contextlib import ExitStack
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import struct
import sys
from zipfile import ZipFile

LATTICE = "primary2048-all580-native-pair-lattice-bounds-h-v1/report.json"
MODEL = "weighted-complete-noise-endpoint-manifest-h-v1/manifest.json"
SOURCE = "full-noise-reblocked-source2048-h-v1/manifest.json"
MIN_CODE, MAX_CODE = 1 << 23, (1 << 24) - 1


def require(ok, context):
    if not ok:
        raise ValueError(context)


def pinned(raw, pin):
    require(sha256(raw).hexdigest() == pin, f"SHA-256 mismatch: {pin}")
    return raw


def index_for(tile, y, x, scale):
    tile_y, tile_x = divmod(tile, 256)
    step = 8 * scale
    return (tile_y * step + y) * (2048 * scale) + tile_x * step + x


def source_terms(endpoint):
    terms = {int(j): F(q) for j, q in endpoint["sourceCoefficients"].items()}
    require(all(0 <= j < 256 for j in terms), "source coordinate")
    require(sum(terms.values()) / 8 == F(endpoint["knownMeanExact"]), "source coefficient sum")
    return terms


def key(row):
    return row["caseId"], row["endpointId"], row["globalField"]


def load_inputs(work, config):
    return [json.loads(pinned((work/name).read_bytes(), config["inputs"][name]))
            for name in (LATTICE, MODEL, SOURCE)]


def sample_code(sample):
    bits, = struct.unpack("<I", bytes.fromhex(sample["littleEndianHex"]))
    exp = bits >> 23
    require(0 < exp < 255 and exp == sample["exponentBits"], "sample exponent")
    step = F(2) ** (exp - 150)
    code = MIN_CODE + (bits & (MIN_CODE-1))
    require(code * step == F(sample["value"]), "sample value")
    return code, step


def organize(lattice):
    by_tile = defaultdict(lambda: defaultdict(list))
    historical = {}
    for row in lattice["comparisons"]:
        case, endpoint, tile = key(row)
        ref = F(row["referenceExact"])
        native = F(row["nativeCompensatedExact"])
        require(ref and abs(native-ref)*20 > abs(ref) and F(row["compensationExact"]) == 0,
                "original failure")
        samples = row["decodedNativeSamples"]
        data = [(s["file"], s["sampleIndex"], *sample_code(s)) for s in samples]
        require(len(data) == 2 and data[0][3] == data[1][3], "paired sample grid")
        a,b = data
        step = a[3]
        require((a[2]-b[2])*step == native, "historical native difference")
        limit = abs(ref)/20
        lo,hi = max(MIN_CODE-MAX_CODE, -((limit-ref)//step)), min(MAX_CODE-MIN_CODE, (ref+limit)//step)
        feasible = lo <= hi
        historical[case,endpoint,tile] = ref,native,feasible
        if feasible:
            if b < a:
                a,b,lo,hi = b,a,-hi,-lo
            by_tile[case,tile][a,b].append((lo,hi))
    require(len(historical) == 580 and sum(item[2] for item in historical.values()) == 407,
            "exact historic witness scope")
    return by_tile,historical


def pair_options(pair, limits):
    a,b = pair
    lo = max(a for a,_ in limits)
    hi = min(b for _,b in limits)
    for budget in (1,2):
        options = []
        for left,right in product(range(-budget,budget+1),repeat=2):
            ca,cb = a[2] + left,b[2] + right
            if MIN_CODE <= ca <= MAX_CODE and MIN_CODE <= cb <= MAX_CODE and lo <= ca-cb <= hi:
                options.append((left,right))
        if options:
            return budget, sorted(options, key=lambda t: (sum(map(abs,t)),t))
    raise ValueError("v162 pair requires more than two ULP")


def selector_terms(endpoint, tile, scale, files):
    for address, weight in endpoint["selector"].items():
        c,y,x = map(int,address.split(":"))
        require(0 <= c < len(files) and 0 <= x < 8*scale and 0 <= y < 8*scale, "output coordinate")
        yield (files[c]["file"],index_for(tile,y,x,scale)), F(weight)


def read_module(path, pin):
    # Compile the already-read bytes to avoid importing a mutable file a second time.
    raw = pinned(path.read_bytes(),pin)
    namespace = {"__name__": "pinned_plane_reader"}
    exec(compile(raw,str(path),"exec"),namespace)
    return namespace["ReadOnlyFloatPlane"]


def measure_case(archive, row, case, report, tiles, historical, endpoints, configs,
                 native_root, source_cache, plane_reader, totals):
    native_name = f"case-{case}.json"
    metadata = json.loads(pinned((native_root/native_name).read_bytes(),report["nativeMetadataPins"][native_name]))
    output = next(r["snapshot"] for r in metadata["outputs"] if r["role"] == "integration")
    width = output["width"]
    require(width == output["height"] and width in (2048,4096) and output["bitsPerSample"] == 32,
            "native integration plane shape")
    scale = width // 2048
    files = sorted(output["channelFiles"], key=lambda p:p["channel"])
    require([r["channel"] for r in files] == list(range(output["channels"])), "channel list")
    directory = row["emission"]["file"].rsplit("/",1)[0]
    summary = json.loads(pinned(archive.read("replay/"+row["emission"]["file"]), row["emission"]["sha256"]))
    require(summary["caseId"] == metadata["id"] == case and summary["rawAudit"]["status"] ==
            "PASS_RAW_FINITE_SUPPORT_AND_OBSERVED_RANGE", "archived case identity")
    require(summary["globalFields"] == [0,65536], "field index contract")
    status = {}
    for result in summary["endpoints"]:
        item = result["fieldStatusFiles"]["status"]
        current = pinned(archive.read(f"replay/{directory}/{item['file']}"),item["sha256"])
        require(len(current) == item["bytes"] == 65536, "field status extent")
        status[result["endpointId"]] = current
    totals["affectedCases"] += 1
    tile_report = []
    with ExitStack() as stack:
        image = {p["file"]:stack.enter_context(plane_reader(native_root/p["file"],
                    native_root,p["sha256"],width,32)) for p in files}
        totals["nativePlanesRehashed"] += len(image)
        for tile,pairs in sorted(tiles.items()):
            changes = {}
            option_sets = []
            for pair, limits in sorted(pairs.items()):
                budget, options = pair_options(pair,limits)
                destination = []
                for leaf,ix,n,step in pair:
                    require(F(image[leaf][ix]) == n*step, "stored output sample")
                    require((leaf,ix) not in changes,"disjoint ordered pairs")
                    changes[leaf,ix] = (len(option_sets),len(destination),step)
                    destination.append((leaf,ix))
                totals[f"minimum{budget}UlpPairs"] += 1
                option_sets.append(options)

            checks = []
            for eid,flags in status.items():
                endpoint = endpoints[eid]
                flag = flags[tile]
                if not endpoint.get("selector"):
                    require(flag == 32, "missing selector on estimated endpoint")
                    continue
                terms = dict(selector_terms(endpoint,tile,scale,files))
                active = [(q,changes[pos]) for pos,q in terms.items() if pos in changes]
                if not active:
                    continue
                flag = flags[tile]
                if not flag & 1:
                    require(flag in (16,32),"unsupported untouched by arithmetic")
                    totals["sharedWithNonEstimated"] += 1
                    continue
                require(flag in (9,11,13,15) and (flag & 2 or not flag & 4), "frozen estimated flag")
                totals["affectedEstimated"] += 1
                model = configs[endpoint["logicalCaseId"]]
                require(model["scale"] == scale and model["plannedCanonicalNativeCaseId"] ==
                        summary["nominalCanonicalId"], "endpoint-to-case binding")
                bank = model["plannedInputVarianceBankId"]
                source = source_terms(endpoint)
                reference = F(0)
                for j,q in source.items():
                    exposure, position = divmod(j,64)
                    y,x = divmod(position,8)
                    reference += q * F(source_cache[bank,exposure][index_for(tile,y,x,1)])
                expected = sum((F(image[file][ix])*q for (file,ix),q in terms.items()),F(0))
                expected -= sum(source.values())*F(3,8)
                radius = abs(reference)/20 if reference else None
                error = expected-reference
                rel_ok = radius is not None and abs(error)<=radius
                abs_ok = abs(error)<=F(1,10**6)
                actual_flag = 1 + (2 if radius is not None else 0) + (4 if rel_ok else 0) + (8 if abs_ok else 0)
                require(actual_flag == flag, f"baseline status {case}/{tile}/{eid}")
                historic = historical.get((case,eid,tile))
                if historic:
                    require((reference,expected) == historic[:2],"exact historical witness replay")
                if historic and historic[2]:
                    totals["targetedFailuresReplayed"] += 1
                if rel_ok:
                    totals["historicalRelativePassesTouched"] += 1
                checks.append((eid, active, error, radius, rel_ok, abs_ok, bool(historic and historic[2])))

            winners = 0
            first_stats = None
            min_relative_losses = len(checks)
            min_absolute_losses = len(checks)
            options_checked = 0
            any_pass = Counter()
            for combination in product(*option_sets):
                options_checked += 1
                relative_losses = absolute_losses = 0
                for eid, active, error, radius, rel_ok, abs_ok, target in checks:
                    shift = sum((q*step*combination[pair][end] for q,(pair,end,step) in active),F(0))
                    after = abs(error+shift)
                    require(not target or after <= radius,"candidate misses targeted witness")
                    relative_failed = rel_ok and after > radius
                    absolute_failed = abs_ok and after > F(1,10**6)
                    relative_losses += relative_failed
                    absolute_losses += absolute_failed
                    if not relative_failed and not absolute_failed:
                        any_pass[eid] += 1
                min_relative_losses = min(relative_losses,min_relative_losses)
                min_absolute_losses = min(absolute_losses,min_absolute_losses)
                winners += not (relative_losses or absolute_losses)
                if first_stats is None:
                    first_stats = (relative_losses,absolute_losses)
            totals["tilesExamined"] += 1
            totals["boundedAssignmentsChecked"] += options_checked
            totals["tilesPreservingAllExistingPasses"] += bool(winners)
            totals["minimumRelativeLossesOverAssignments"] += min_relative_losses
            totals["minimumAbsoluteLossesOverAssignments"] += min_absolute_losses
            totals["firstAssignmentRelativeLosses"] += first_stats[0]
            totals["firstAssignmentAbsoluteLosses"] += first_stats[1]
            totals["historicallyPassingEndpointsLostInEveryAssignment"] += sum(
                not any_pass[eid] for eid, *_ in checks)
            tile_report.append([case,tile,options_checked,winners,min_relative_losses,min_absolute_losses,
                              *first_stats])
    return tile_report


def main():
    script, work, replay_path, reader, output = map(Path,sys.argv)
    config_raw = script.with_name("protocollo.json").read_bytes()
    config = json.loads(config_raw)
    lattice,model,source = load_inputs(work,config)
    native_root = work/"primary2048-native-bank-00-001-h-v1"
    by_tile, historical = organize(lattice)
    selected = defaultdict(dict)
    for (case,tile), pairs in by_tile.items():
        selected[case][tile] = pairs
    endpoints = {e["id"]:e for e in model["endpoints"]}
    configs = {c["id"]:c for c in model["logicalConfigurations"]}
    source_rows = {(r["varianceBankId"],r["exposure"]):r["original"]
                   for r in source["records"] if r["bankId"] == "bank-00"}
    totals = Counter()
    details = []
    plane_reader = read_module(reader,config["planeReaderSha256"])
    with replay_path.open("rb") as raw:
        from hashlib import file_digest
        require(file_digest(raw,"sha256").hexdigest() == config["replayArchiveSha256"],"replay archive")
    with ZipFile(replay_path) as archive, ExitStack() as source_stack:
        report = json.loads(archive.read("replay/report.json"))
        rows = {row["caseId"]:row for row in report["caseSummaries"]}
        require(len(rows)==64 and selected.keys() <= rows.keys(),"64 historical cases")
        require(report["modelSha256"] == config["inputs"][MODEL] and
                report["sourceManifestSha256"] == config["inputs"][SOURCE],"frozen source/model")
        class SourceCache(dict):
            def __missing__(self, key):
                info = source_rows[key]
                plane = source_stack.enter_context(plane_reader(work/info["file"],work,info["sha256"],2048,64,True))
                self[key] = plane
                return plane
        source_cache = SourceCache()
        for case, tiles in sorted(selected.items()):
            details.extend(measure_case(archive,rows[case],case,report,tiles,historical,
                endpoints,configs,native_root,source_cache,plane_reader,totals))
        totals["sourcePlanesRehashed"] = len(source_cache)
    require(totals["minimum1UlpPairs"] == 350 and totals["minimum2UlpPairs"] == 3
            and totals["targetedFailuresReplayed"] == 407,"v162 completeness")
    result = dict(schema="BKL046_SHARED_FLOAT32_COLLATERAL_REPLAY_V1",
        protocolSha256=sha256(config_raw).hexdigest(),counts={k:totals[k] for k in (
            "affectedCases","affectedEstimated","sharedWithNonEstimated","targetedFailuresReplayed",
            "historicalRelativePassesTouched","nativePlanesRehashed","sourcePlanesRehashed",
            "minimum1UlpPairs","minimum2UlpPairs","tilesExamined","boundedAssignmentsChecked",
            "tilesPreservingAllExistingPasses","minimumRelativeLossesOverAssignments",
            "minimumAbsoluteLossesOverAssignments","firstAssignmentRelativeLosses",
            "firstAssignmentAbsoluteLosses","historicallyPassingEndpointsLostInEveryAssignment")},
        detailsSha256=sha256(json.dumps(details,separators=(",",":")).encode()).hexdigest(),
        originalFailuresPreserved=580,nativeExecutions=0,scientificClosures=0)
    body = json.dumps(result,indent=2,sort_keys=True)+"\n"
    with output.open("x",encoding="utf-8",newline="\n") as file:
        file.write(body)
    print(body,end="")


if __name__ == "__main__":
    main()
