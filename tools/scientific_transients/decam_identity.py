"""DECam primary header identity for the private S1 archive export."""
import hashlib
import json
import re

from tools.pixinsight.local_pilot.broker import require


def exposure_ref(stream, image_sha, metadata_sha):
    """Check the primary header and full image in one pass on the same stream."""
    header = bytearray()
    values = {}
    keys = {'SIMPLE', 'INSTRUME', 'EXPNUM', 'DTACQNAM'}
    while True:
        block = stream.read(2880)
        require(len(block) == 2880 and len(header) + 2880 <= 1048576
                and all(32 <= c <= 126 for c in block), 'DECAM_HEADER')
        header.extend(block)
        for i in range(0, 2880, 80):
            card = block[i:i+80].decode('ascii')
            key = card[:8].strip().upper()
            if key == 'END':
                require(block[i:] == b'END'.ljust(2880-i), 'DECAM_END')
                break
            if len(header) == 2880 and i == 0:
                require(key == 'SIMPLE', 'DECAM_PRIMARY')
            if key in keys:
                require(key not in values and card.startswith(key.ljust(8) + '= '),
                        'DECAM_KEY')
                values[key] = card[10:].strip()
        else:
            continue
        break
    require(values.keys() == keys and re.fullmatch(r'T *(?:/.*)?', values['SIMPLE'])
            and re.fullmatch(r"'DECam *' *(?:/.*)?", values['INSTRUME'], re.I),
            'DECAM_INSTRUMENT')
    number = re.fullmatch(r'([1-9][0-9]{0,7}) *(?:/.*)?', values['EXPNUM'])
    name = re.fullmatch(r"'(?:[^'/]+/|/)*DECam_([0-9]{8})\.fits\.fz *' *(?:/.*)?",
                        values['DTACQNAM'], re.I)
    require(number is not None and name is not None and int(number[1]) == int(name[1]), 'DECAM_EXPOSURE')
    digest = hashlib.sha256(header)
    require(digest.hexdigest() == metadata_sha, 'DECAM_METADATA')
    while chunk := stream.read(1024 * 1024):
        digest.update(chunk)
    require(digest.hexdigest() == image_sha, 'DECAM_IMAGE')
    identity = json.dumps(['DECam', 'exposure', number[1]], separators=(',', ':'))
    return hashlib.sha256(identity.encode('ascii')).hexdigest()[:32]
