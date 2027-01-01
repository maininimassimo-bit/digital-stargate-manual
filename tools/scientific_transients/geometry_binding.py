"""Offline S1 DECam overlap audit. The caller supplies independent trusted pins."""
import hashlib
import json
import re

from tools.pixinsight.local_pilot.broker import encode, require
from .queue import digest, fields
from .snapshot_overlap import compare_snapshot


def _vector(value, size):
    require(type(value) is list and len(value) == size, 'S1_GEOMETRY_SIZE')
    return value


def _point(value, limits):
    for x, (lo, hi) in zip(_vector(value, 2), limits):
        require(type(x) in (float, int) and lo <= x < hi, 'S1_GEOMETRY_POINT')


def compare_geometry(raw, bundle, *, bundle_sha256, selection_sha256,
                     snapshot_sha256, state_ref, worker_id, owner_ref):
    """Match ordered detector coordinates to a separately pinned selection.

    Bundle is canonical JSON with geometry rows and ordered identity rows.
    Each identity adds the archive exposure id to a snapshot candidate.
    Coordinates are zero-based for 2046 by 4094 arrays. Only the supplied
    bundle pin binds positions and calibration names to the identities.
    No WCS, provenance, authentication or independence claim.
    """
    require(type(bundle) is bytes and 0 < len(bundle) <= 1024 * 1024
            and type(bundle_sha256) is str and digest(bundle_sha256)
            and hashlib.sha256(bundle).hexdigest() == bundle_sha256,
            'S1_GEOMETRY_PIN')
    try:
        doc = json.loads(bundle.decode('ascii'))
        canonical = encode(doc)
    except (ValueError, RecursionError, OverflowError):
        require(False, 'S1_GEOMETRY_JSON')
    require(bundle == canonical, 'S1_GEOMETRY_JSON')
    fields(doc, {'geometry', 'identities'})
    identities = iter(_vector(doc['identities'], 177))
    groups, chips, seen = [], set(), set()
    for row in _vector(doc['geometry'], 59):
        fields(row, {'chip', 'ids', 'refs', 'sky', 'xy'})
        chip = row['chip']
        require(type(chip) is int and 1 <= chip <= 62 and chip not in chips,
                'S1_GEOMETRY_CHIP')
        chips.add(chip)
        _point(row['sky'], ((0, 360), (-90, 90)))
        for xy in _vector(row['xy'], 3):
            _point(xy, ((0, 2046), (0, 4094)))
        for refs in _vector(row['refs'], 3):
            for name in _vector(refs, 3):
                require(type(name) is str and name.endswith(f'_{chip:02d}.fits'),
                        'S1_GEOMETRY_CALIBRATION')
        group = []
        for exp in _vector(row['ids'], 3):
            frame = next(identities)
            fields(frame, {'id', 'exposureRef', 'sha256', 'metadataSha256'})
            require(type(exp) is str and re.fullmatch('[1-9][0-9]*', exp)
                    and exp not in seen and frame.pop('id') == exp,
                    'S1_GEOMETRY_ORDER')
            seen.add(exp)
            group.append(frame)
        groups.append(group)
    result = compare_snapshot(raw, groups, snapshot_sha256=snapshot_sha256,
                              selection_sha256=selection_sha256, state_ref=state_ref,
                              worker_id=worker_id, owner_ref=owner_ref)
    return dict(result, geometryBundleSha256=bundle_sha256)
