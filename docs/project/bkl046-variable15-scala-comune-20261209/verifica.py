"""Reconcile Variable15 measurements at one common output sampling scale."""
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import runpy
import sys


DISK = Path('O:/')
VERIFIER = DISK / 'BKL046-Variable15-verifica-ricevuta-20261203/verifica.py'
PREDICTIONS = DISK / 'BKL046-Variable15-fixture-riferimento-Square-20261203/previsioni.zip'
HISTORICAL = DISK / 'BKL046-Variable15-copertura-nativa-20261203/riscontro.json'


def exact(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f'Input differs: {path.name}')
    return raw


def blocks(coordinates):
    mapping = {tuple(point): i for i,point in enumerate(coordinates)}
    if len(mapping) != len(coordinates):
        raise ValueError('Duplicate output coordinates')
    return [tuple(mapping[key] for key in group) for x,y in sorted(mapping)
            if x % 2 == 0 and y % 2 == 0
            for group in [((x,y),(x+1,y),(x,y+1),(x+1,y+1))]
            if all(key in mapping for key in group)]


def aggregate(samples, cells, guard):
    return [[math.fsum(item[channel][1] for item in local)/4
             if all(item[channel][0] > guard for item in local) else None
             for channel in range(3)]
            for cell in cells for local in [[samples[index] for index in cell]]]


def compare(a,b):
    common = [abs(x-y) for ra,rb in zip(a,b,strict=True) for x,y in zip(ra,rb,strict=True)
              if x is not None and y is not None]
    mismatch = sum((x is None) != (y is None) for ra,rb in zip(a,b,strict=True)
                   for x,y in zip(ra,rb,strict=True))
    return {'pairedChannels':len(common),'supportMismatch':mismatch,'maxAbs':max(common) if common else None}


def expected_discrimination(ref,cells,guard):
    cases = {}
    for key,hypotheses in ref['predictions'].items():
        if '/projective' not in key:
            continue
        pattern = key.split('/')[0]
        coarse = {h:aggregate(values,cells,guard) for h,values in hypotheses.items()}
        for a,b in combinations(sorted(coarse),2):
            comparison = compare(coarse[a],coarse[b])
            record = cases.setdefault(pattern,{}).setdefault(f'{a} | {b}',[])
            if comparison['maxAbs'] is not None:
                record.append(comparison['maxAbs'])
    result = {}
    for pattern,pairs in cases.items():
        if len(pairs) != 15 or any(not values for values in pairs.values()):
            raise ValueError('Missing paired support between conventions')
        result[pattern] = min(max(deltas) for deltas in pairs.values())
    return result


def main(args):
    exact(VERIFIER,'99909d49dd191a2c5c7e1294dd479f237d924c4120a72206e0641552663f05d3')
    helper = runpy.run_path(str(VERIFIER))
    historical = json.loads(exact(HISTORICAL,'eedfd0d641aa996ab9078c9b522cf5deb57394ca22143f659ba80cd779918d70'))
    if historical['build'] != 1706 or historical['verifiedNativeHistoricalGridCases'] != 21 or historical['currentBuildQualified']:
        raise ValueError('Historical native scope differs')
    ref = helper['oracle'](PREDICTIONS)
    cells = blocks(ref['coordinates'])
    if not cells:
        raise ValueError('No aligned 2x2 cells')
    receipt_pin = None
    if args:
        if len(args) != 2:
            raise ValueError('Usage: verifica.py [receipt.json receipt-sha256]')
        receipt_pin = args[1]
        receipt = json.loads(exact(Path(args[0]),receipt_pin))
    else:
        receipt = helper['synthetic'](ref)
    numeric = helper['evaluate'](receipt,ref)
    rows = helper['ingest'](receipt,ref)
    config = helper['CONFIG']
    summaries = []
    for key in sorted(ref['predictions']):
        by_method = {method:aggregate(rows[key,method],cells,helper['GUARD']) for method in config}
        summaries.append({'case':key, 'comparisons': {f'{a} | {b}':compare(by_method[a],by_method[b])
                                                      for a,b in combinations(config,2)}})
    discrimination = expected_discrimination(ref,cells,helper['GUARD'])
    print(json.dumps({'protocol':'BKL046_VARIABLE15_COMMON_OUTPUT_SCALE_V1','storedScale':2,'commonSamplingScale':1,
                      'alignedFullCellsPerCase':len(cells),'baseSampleCoordinates':len(ref['coordinates']),
                      'squareConventionOnFineGrid':numeric['squareConvention'],
                      'minimumPairwiseProjectiveDiscriminationAfterAggregation':discrimination,
                      'historicNativeBuild':1706,'historicCases':21,'coarseCases':len(summaries),
                      'builtInSyntheticInput':not args,'comparedReceiptSha256':receipt_pin,'comparisons':summaries,
                      'nativeCustodyVerified':False,'nativeExecutions':0,'scientificClosure':False},
                     sort_keys=True,allow_nan=False))


if __name__ == '__main__':
    main(sys.argv[1:])
