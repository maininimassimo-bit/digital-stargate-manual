import json
from hashlib import sha256
from pathlib import Path
import sys


def main(root, runtime, engine, scratch, protocol, destination):
    spec = json.loads(protocol.read_bytes())
    independent = root / "BKL046-N11B-ACS-drizzle-incertezza-ERR-20261203" / "verifica.py"
    correlations = root / "BKL046-N11B-ACS-covarianza-ERR-ingresso-20261203" / "sintesi.json"

    def read_pinned(path, pin):
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError(f"Pin differs: {path.name}")
        return raw

    sky = {(row["file"], row["chip"]): row for row in
           json.loads(read_pinned(correlations, spec["correlationsSha256"]))["files"]}
    source = read_pinned(independent, spec["priorProgramSha256"]).decode().replace("\r\n", "\n")
    needle = "inputSigmaCounts=np.where(usable,sigma,0),backgroundErr="
    if source.count(needle) != 1:
        raise ValueError("Pinned frame annotation changed")
    source = source.replace(needle, 'inputSigmaCounts=np.where(usable,sigma,0),fileName=name,extVer=scan["chip"],backgroundErr=')
    scope = {"__name__": "pinned_err", "__file__": str(independent)}
    exec(compile(source, str(independent), "exec"), scope)

    def simulate(frames, coadd, product, support, parameters, draws, seed, np):
        _, scale, pixfrac, alignment, phase = parameters
        fraction, gradient = scope["projection"](product, support, scale, phase, np)
        frame = frames[0]
        sigma = frame["inputSigmaCounts"]
        pixels = np.zeros(sigma.shape, dtype=np.float32)
        influence = np.zeros(sigma.shape, dtype=np.float64)
        output_diag = np.zeros(gradient.shape, dtype=np.float64)

        def transform(data):
            image, _, context = coadd([dict(frame, science=data)], scale, pixfrac, alignment, phase, "equal")
            if not np.array_equal(context, product[2]):
                raise ValueError("Basis image changed Drizzle support")
            return np.where(support, image, 0).ravel().astype(np.float64)

        for y, x in zip(*np.nonzero(sigma), strict=True):
            pixels[y, x] = sigma[y, x]
            out = transform(pixels)
            influence[y, x] = out @ gradient
            output_diag += (out * gradient) ** 2
            pixels[y, x] = 0

        test_vector = np.random.default_rng(seed).standard_normal(sigma.shape)
        via_basis = float((influence * test_vector).sum())
        via_drizzle = float(transform((sigma * test_vector).astype(np.float32)) @ gradient)
        if not np.isclose(via_basis, via_drizzle, rtol=2e-6, atol=1e-8):
            raise ValueError("Input-to-aperture Jacobian did not replay mixed noise")

        baseline = float((influence ** 2).sum())
        row = sky[(frame["fileName"], frame["extVer"])]
        models = {}
        for clip in ("clip4", "clip6"):
            lags = row[clip]["lowerHalfScatter"]["observed"]["lags"]
            kernel = np.zeros((128, 128))
            kernel[0, 0] = 1
            adjusted = baseline
            for key, quantiles in lags.items():
                dy, dx = map(int, key.split(","))
                rho = quantiles[1]
                kernel[dy, dx] = kernel[-dy, -dx] = rho
                h, w = influence.shape
                y, yy, x, xx = max(0, -dy), max(0, dy), max(0, -dx), max(0, dx)
                ny, nx = h - abs(dy), w - abs(dx)
                a, b = influence[y:y+ny, x:x+nx], influence[yy:yy+ny, xx:xx+nx]
                adjusted += 2 * rho * float((a * b).sum())
            eigen = float(np.fft.fft2(kernel).real.min())
            if eigen <= 0 or adjusted <= 0:
                raise ValueError("Empirical truncated covariance model is not positive definite")
            models[clip] = dict(errSd=float(np.sqrt(adjusted)), spectralMinimum=eigen)

        return dict(fraction=fraction, drizzledErrSd=float(np.sqrt(baseline)),
                    diagonalOutputErrSd=float(np.sqrt(output_diag.sum())),
                    models=models, file=frame["fileName"], chip=frame["extVer"],
                    jacobianAbsoluteCheck=abs(via_basis - via_drizzle))

    scope["simulate"] = simulate
    scope["main"](root, runtime, engine, scratch, protocol, destination)


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
