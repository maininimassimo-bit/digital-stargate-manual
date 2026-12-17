"""Read the actual held FITS files into the frozen per-star stamp geometry."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from fonte_r4 import open_record


def load(root, geometry):
    sys.path.insert(0,str(root / "BKL046-ACS-WFC-runtime-7.2.0"))
    from astropy.io import fits
    import numpy as np
    plans = {(row["field"],row["visit"]):row for row in json.loads(geometry.read_bytes())}
    for line in sys.stdin:
        request = json.loads(line)
        if request == {"command":"finish"}:
            print('{"status":"finished"}',flush=True)
            return
        plan = plans[request["field"],request["visit"]]
        result = {star["id"]:{} for star in plan["stars"]}
        for role, prop in (("science","pixels"),("mask","mask")):
            item = request["files"][role]
            spec = plan["images"][role]
            path = Path(item["path"])
            if item["fitsSha256"] != spec["sha256"]:
                raise ValueError("SAMPLER_PATH_PIN")
            with open_record(path) as stream:
                if file_digest(stream,"sha256").hexdigest() != spec["sha256"]:
                    raise ValueError("SAMPLER_FITS_PIN")
                stream.seek(0)
                with fits.open(stream,memmap=False,do_not_scale_image_data=True) as images:
                    image = images[0].data
                    if image.shape != (spec["height"],spec["width"]):
                        raise ValueError("SAMPLER_FITS_GEOMETRY")
                    for star in plan["stars"]:
                        x,y = star[role+"Center"]
                        stamp = image[y-4:y+5,x-4:x+5]
                        if stamp.shape != (9,9):
                            raise ValueError("SAMPLER_STAMP_SCOPE")
                        result[star["id"]][prop] = stamp.astype(
                            float if role == "science" else np.uint16).ravel().tolist()
        print(json.dumps(dict(status="sampled",samples=result),allow_nan=False),flush=True)


if __name__ == "__main__":
    load(Path(sys.argv[1]),Path(sys.argv[2]))
