import json
from hashlib import sha256
from pathlib import Path
import sys


PRIOR_PROGRAM = "5ec29e942ffcf669eb918e3fe818dc2e8669b30eb2c96808bc8cf455c6559e43"
PRIOR_REPORT = "df1172703b5c92eb63bb198c61d5be86a62335caaa8d4d282d3c1f111dccade0"


def exact(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def main(proposal, work, runtime, old_program, old_report, report):
    source = exact(old_program, PRIOR_PROGRAM).decode().replace("\r\n", "\n")
    previous = json.loads(exact(old_report, PRIOR_REPORT))
    sys.path.insert(0, str(runtime))
    import numpy as np

    rng = np.random.default_rng(510604)
    diagnostics = []
    fields = []
    blocks = []
    row_means, col_means = [], []

    def spatial(refs, data):
        centered = data - data.mean()
        ys, xs = centered.mean(axis=1), centered.mean(axis=0)
        dr = centered - ys[:, None] - xs
        whole_variance = float(np.mean(centered**2))
        if not np.isclose(whole_variance, np.mean(ys**2)+np.mean(xs**2)+np.mean(dr**2), rtol=2e-13, atol=1e-12):
            raise ValueError("Orthogonal row-column variance decomposition did not close")

        def nearby(a):
            h, w = a.shape
            result = {}
            for dy, dx in ((0,1),(1,0),(1,1),(1,-1),(0,2),(2,0),(0,16),(16,0),(0,64),(64,0)):
                y, yy, x, xx = max(0,-dy), max(0,dy), max(0,-dx), max(0,dx)
                ny, nx = h-abs(dy), w-abs(dx)
                result[f"{dy},{dx}"] = float(np.corrcoef(a[y:y+ny,x:x+nx].ravel(),
                                                        a[yy:yy+ny,xx:xx+nx].ravel())[0,1])
            return result

        def block_ratio(a):
            h, w = a.shape
            samples = a.reshape(h//2, 2, w//2, 2).transpose(1,3,0,2).reshape(4,-1)
            return float(np.var(samples.sum(axis=0),ddof=1) / np.var(samples,axis=1,ddof=1).sum())

        control = rng.permutation(dr.ravel()).reshape(dr.shape)
        block = dr[:2048,:2688].reshape(32,64,42,64).mean(axis=(1,3))
        obs = dict(pair=refs,
                   rowVarianceOverTotal=float(np.mean(ys**2)/whole_variance),
                   columnVarianceOverTotal=float(np.mean(xs**2)/whole_variance),
                   originalLags=nearby(centered), afterRowColumnLags=nearby(dr), permutedLags=nearby(control),
                   normalizedBlockVarianceRatio=block_ratio(dr), permutedBlockVarianceRatio=block_ratio(control),
                   block64MeansAdUQuantiles=np.quantile(block,[.05,.5,.95]).tolist())
        diagnostics.append(obs)
        fields.append(dr.astype(np.float32))
        blocks.append(block)
        row_means.append(ys)
        col_means.append(xs)

    anchor = "        scaled_variance = float(np.var(residual, ddof=1))"
    if source.count(anchor) != 1:
        raise ValueError("Pinned pair diagnostic boundary changed")
    source = source.replace(anchor, anchor + '\n        spatial([row_a["inputRef"],row_b["inputRef"]],residual)')
    env = {"__name__": "pinned_flat_pair", "__file__": str(old_program), "spatial": spatial}
    exec(compile(source, str(old_program), "exec"), env)
    # Replay the exact initial report. Only write the enriched result after it matches.
    scratch = report.with_name(report.stem + "-replay.json")
    env["main"](proposal, work, runtime, scratch)
    if json.loads(scratch.read_bytes()) != previous:
        raise ValueError("Previous pair reports did not replay")
    scratch.unlink()

    cross = []
    for i, j in ((i,j) for i in range(len(fields)) for j in range(i+1,len(fields))):
        cross.append(dict(pairs=[diagnostics[i]["pair"],diagnostics[j]["pair"]],
                          residualPixels=float(np.corrcoef(fields[i].ravel(),fields[j].ravel())[0,1]),
                          residualBlock64=float(np.corrcoef(blocks[i].ravel(),blocks[j].ravel())[0,1]),
                          rowMeans=float(np.corrcoef(row_means[i],row_means[j])[0,1]),
                          columnMeans=float(np.corrcoef(col_means[i],col_means[j])[0,1])))
    result = dict(schema="BKL051_M51_PAIR_SPATIAL_RESIDUALS_V1", previousReportSha256=PRIOR_REPORT,
                  pairs=diagnostics, betweenPairs=cross, scientificClosures=0,
                  independenceQualified=False, readNoiseQualified=False, nativeExecutions=0)
    with report.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
