"""Transfer empirical covariance scale between frozen whole exposure groups."""

from collections import defaultdict
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

import numpy as np


DETAILS='27f55b72c56b33df15dba0d99871bb100f34237a8a15d3e06072897049b1ee0c'
M51='dc24a94ef041714587cfb0f3790177a6ff1322cff1f3c0efe8d1f842c2947c53'
PROTOCOL='a75b6f68cae31cadb94c62583d88d798bff0fc6e73cbc25e0c0fb2d4159fb63f'


def load(path,pin,compressed=False):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f'Input fingerprint differs: {Path(path).name}')
    return json.loads(gzip.decompress(raw) if compressed else raw)


def log_ratio(row,model):
    factor=1+row['models'][model]['relativeVarianceError']
    if not factor>0:
        raise ValueError('Nonpositive predicted/empirical variance ratio')
    return float(np.log(factor)/2)


def pair_medians(rows,model):
    grouped=defaultdict(list)
    for row in rows:
        grouped[row['pair']].append(log_ratio(row,model))
    return {pair:float(np.median(values)) for pair,values in sorted(grouped.items())}


def transfer(table,source,target,phase,m51factor):
    training=table[source,phase]; testing=table[target,phase]
    source_pairs=pair_medians(training,'diagonal')
    target_pairs=pair_medians(testing,'diagonal')
    shared_pairs=pair_medians(testing,'sharedWeights')
    if set(target_pairs)!=set(shared_pairs):
        raise ValueError('Held-out pair coverage differs between models')
    correction=-float(np.median(list(source_pairs.values())))
    rows=[]
    for pair,prediction in target_pairs.items():
        rows.append({'heldPair':pair,'stdRatioDiagonal':float(np.exp(prediction)),
                     'stdRatioSharedWeights':float(np.exp(shared_pairs[pair])),
                     'stdRatioTransferredCanon':float(np.exp(prediction+correction)),
                     'stdRatioTransferredM51DifferentAperture':float(np.exp(prediction)*m51factor)})
    variants=['stdRatioDiagonal','stdRatioSharedWeights','stdRatioTransferredCanon','stdRatioTransferredM51DifferentAperture']
    return {'trainSeries':source,'testSeries':target,'phase':phase,'trainPairs':len(source_pairs),
            'targetPairs':len(target_pairs),'rowCount':len(testing),'canonFitFactor':float(np.exp(correction)),
            'medianAbsLogStdError':{variant:float(np.median([abs(np.log(row[variant])) for row in rows]))
                                    for variant in variants}, 'rows':rows}


def main(details,m51,protocol):
    rows=load(details,DETAILS,True)
    m51=load(m51,M51)
    protocol=load(protocol,PROTOCOL)
    factors={name:value['exactToDiagonalPredictedStdMedian'] for name,value in m51['methods'].items()}
    if set(factors)!={'red','blue'} or len(rows)!=2340:
        raise ValueError('Frozen calibration coverage differs')
    reference=float(np.median(list(factors.values())))
    table=defaultdict(list)
    for row in rows:
        table[row['series'],row['phase']].append(row)
    results=[]
    for source,target in (('biases','darks'),('darks','biases')):
        for phase,coords in enumerate(protocol['phaseXY']):
            result=transfer(table,source,target,phase,reference)
            if {result['trainPairs'],result['targetPairs']}!={5,8}:
                raise ValueError('Unexpected independent pairs')
            results.append(dict(result,phaseXY=coords))
    return {'schema':'BKL046_NOISE_COVARIANCE_TRANSFER_CANON_CONTROL_V1','m51CircularApertureFactor':reference,
            'trainingDisjointFromTestByWholeSeries':True,'variantsCompared':results,
            'differentApertureM51UsedOnlyAsStressControl':True,'newRawDecodingPerformed':False,
            'nativeExecutions':0,'scientificClosure':False}


if __name__=='__main__':
    print(json.dumps(main(*sys.argv[1:]),sort_keys=True,allow_nan=False))
