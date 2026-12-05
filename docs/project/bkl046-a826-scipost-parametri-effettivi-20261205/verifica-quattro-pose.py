"""Bind all four read-back scipost FITS products to their frozen exposure inputs."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile


POSES = {
    "01": ("MUSE.2014-08-19T09:10:05.503_pst", "96411bf14f2032cc6ebef9266b7444b5987d50cedabce698e142a891afcd80b4"),
    "02": ("MUSE.2014-08-19T09:21:26.136_pst", "c2b0e64630f399682296713f14885249ab5fbe7ab239dc9d84982be3ee779de9"),
    "03": ("MUSE.2014-08-19T09:32:45.366_pst", "6618bc0e4a8efc4f7b0ecbe043c360c60bbe7518878ca037f5caf377c921b05e"),
    "04": ("MUSE.2014-08-19T09:44:05.439_pst", "44c9a9cdd7695d959cca4cdad909f2bf14826558927641bb700efe8e05103357"),
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def inputs(root):
    for tag, (stage, delivery_hash) in POSES.items():
        delivery = (root / f"pacchetto-posa-{tag}" / "consegna.json").read_bytes()
        if digest(delivery) != delivery_hash:
            raise ValueError(f"{tag}: frozen delivery digest differs")
        frozen = json.loads(delivery)
        archive = root / f"risultato-posa{tag}"
        receipt = (archive / "riscontro-scipost.json").read_bytes()
        record = json.loads(receipt)
        if (frozen["stage"] != stage or record["stage"] != stage
                or record["inputTransferSha256"] != frozen["transfer"]["sha256"]
                or record["archiveContentVerified"] is not True
                or record["verifiedInputIfus"] != 24):
            raise ValueError(f"{tag}: archive does not bind to the frozen exposure")
        yield tag, archive, digest(receipt), delivery_hash


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ingressi", type=Path)
    parser.add_argument("historical_contract", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    verifier = Path(__file__).with_name("verifica.py")
    raw = verifier.read_bytes()
    if digest(raw) != "50df1ac6e677504410f3b12bca9810b5057008eb63add1579b716d8d0dcd5943":
        raise ValueError("Individual verifier digest differs")
    bound = list(inputs(args.ingressi))
    spec = importlib.util.spec_from_file_location("dsg_a826_effective", verifier)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(verifier), "exec"), module.__dict__)
    compared = {}
    with tempfile.TemporaryDirectory(prefix="effective-a826-", dir=args.output.parent) as stage:
        for tag, archive, receipt_hash, delivery_hash in bound:
            output = Path(stage) / f"{tag}.json"
            module.evaluate(archive, args.historical_contract, output)
            compared[tag] = json.loads(output.read_bytes())
            if compared[tag]["archiveReceiptSha256"] != receipt_hash:
                raise ValueError(f"{tag}: archive receipt changed during comparison")
            compared[tag]["frozenDeliverySha256"] = delivery_hash
        if list(inputs(args.ingressi)) != bound:
            raise ValueError("Input and archive bindings changed during comparison")
    summary = {
        "schema": "BKL046_A826_SCIPOST_FOUR_EFFECTIVE_PARAMETERS_V1",
        "verifiedExposures": len(compared),
        "individualVerifierSha256": digest(raw),
        "allHistoricalParametersMatched": all(
            not item["missingHistoricalParameters"] and not item["differentSharedParameters"]
            for item in compared.values()
        ),
        "exposures": compared,
        "scientificClosuresAdded": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(summary, out, ensure_ascii=True, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
