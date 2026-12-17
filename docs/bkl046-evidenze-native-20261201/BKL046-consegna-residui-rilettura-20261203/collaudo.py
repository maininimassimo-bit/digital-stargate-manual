import argparse
from copy import deepcopy
import json
from pathlib import Path
import runpy
from shutil import copyfile
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    scope = runpy.run_path(str(Path(__file__).with_name("rileggi.py")))
    root = args.sources / scope["ROOT"]
    bundle = scope["load"](root)
    metadata = bundle[3]
    archive = root / metadata["archiveName"]
    local = scope["validate"](archive, bundle)

    repo = "owner/fixture"
    base = f"repos/{repo}"
    release = f"{base}/releases/2"
    asset = f"{base}/releases/assets/3"
    item = {"id": 3, "name": metadata["archiveName"], "state": "uploaded", "size": metadata["archiveBytes"],
            "digest": "sha256:"+metadata["archiveSha256"], "updated_at": "fixture"}
    default = {
        base: {"id": 1, "full_name": repo, "private": True, "visibility": "private"},
        release: {"id": 2, "tag_name": "fixture", "draft": False, "assets": [item]},
        asset: item,
    }

    def run(fail, staging):
        copies = deepcopy(default)
        if fail == "public":
            copies[base]["private"] = False
        if fail == "wrong_asset":
            copies[release]["assets"] = [{**item, "id": 30}]
        calls = 0

        def pretend(endpoint):
            nonlocal calls
            calls += 1
            data = copies[endpoint]
            return {**data, "updated_at": "changed"} if endpoint == asset and fail == "changed" and calls > 3 else data

        def transfer(endpoint, path):
            if endpoint != asset:
                raise ValueError("Unexpected asset fixture")
            copyfile(archive, path)
            if fail == "corruption":
                with path.open("r+b") as output:
                    old = output.read(1)
                    output.seek(0)
                    output.write(bytes([old[0]^1]))

        return scope["remote"](repo, 1, 2, 3, staging, bundle, api=pretend, download=transfer)

    failed = []
    with TemporaryDirectory(prefix="bkl046-readback-fixture-") as work:
        verified = run(None, Path(work))
        if not verified["remoteContentRead"] or verified["verifiedOriginals"] != 34:
            raise ValueError("Valid fixture did not verify")
        for scenario in ("public", "wrong_asset", "changed", "corruption"):
            try:
                run(scenario, Path(work))
            except ValueError:
                failed.append(scenario)
            else:
                raise ValueError(f"Readback accepted malformed control: {scenario}")
    report = {
        "schema": "BKL046_RESIDUAL_READBACK_LOCAL_QUALIFICATION_V1",
        "localActualArchiveVerified": local,
        "simulatedRemoteMetadataAcceptedWithActualArchive": True,
        "rejectedControls": failed,
        "realRemoteContentRead": False,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(report, output, indent=2, allow_nan=False)
        output.write("\n")


if __name__ == "__main__":
    main()
