"""Assess omission sensitivity of the archived independent M20 contrasts."""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from statistics import median
import sys


PIN='4ca03d4fb54e7f75f6165a08931a47f70102ed74d7cbf1e9a5c2bef2944fd952'
METHODS=('raw','affine','huber1')


def metrics(values):
    middle=median(values)
    return {'mad':median(abs(value-middle) for value in values),'span':max(values)-min(values),
            'allPositive':all(value>0 for value in values)}


def summarize(pairs,visits):
    if len(pairs)<12 or len(visits)<3:
        raise ValueError('Insufficient frozen contrast support')
    base=[metrics([row['raw']['contrastDn'][index] for index in visits]) for row in pairs]
    result={}
    for arm in METHODS:
        estimates=[metrics([row[arm]['contrastDn'][index] for index in visits]) for row in pairs]
        change=[model['mad']-raw['mad'] for model,raw in zip(estimates,base,strict=True)]
        span_change=[model['span']-raw['span'] for model,raw in zip(estimates,base,strict=True)]
        result[arm]={'medianMad':median(row['mad'] for row in estimates),'medianPairedMadChange':median(change),
                     'medianPairedSpanChange':median(span_change),'allPositive':sum(row['allPositive'] for row in estimates),
                     'madImproved':sum(delta < -1e-10 for delta in change),
                     'madWorsened':sum(delta > 1e-10 for delta in change)}
    return result


def main(source):
    raw=Path(source).read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError('Archived M20 contrasts differ')
    original=json.loads(raw)
    if not original['fixedReferenceRanks'] or original['nativeExecutions'] or original['scientificClosures']:
        raise ValueError('Unexpected scope of archival contrasts')
    if len(original['visits'])!=4:
        raise ValueError('Unexpected visit count')
    ranks={}
    for block in original['realContrastRanks']:
        if not block['supportQualified'] or len(block['outcomes'])!=block['pairs']:
            raise ValueError('Reference rank did not qualify')
        pairs=block['outcomes']
        for row in pairs:
            if row['raw']['contrastDn']!=row['constant']['contrastDn']:
                raise ValueError('Constant plane changed the differential control')
            for arm in METHODS[1:]:
                if abs(sum(row[arm]['contrastDn'])-sum(row['raw']['contrastDn']))>1e-8:
                    raise ValueError('Published sum-zero control differs')
        frozen=summarize(pairs,range(4))
        for arm in METHODS:
            if abs(frozen[arm]['medianMad']-block['arms'][arm]['medianTemporalMadDn'])>1e-11:
                raise ValueError('Could not reproduce the original temporal dispersion')
        results=[]
        for sector,visit in product(range(4),range(4)):
            subset=[row for row in pairs if row['sector']!=sector]
            estimated=summarize(subset,[index for index in range(4) if index!=visit])
            results.append({'omittedSector':sector,'omittedVisit':original['visits'][visit],
                            'pairs':len(subset),'estimates':estimated})
        stability={}
        for arm in METHODS[1:]:
            rows=[row['estimates'][arm] for row in results]
            stability[arm]={'madChangeRange':[min(row['medianPairedMadChange'] for row in rows),
                                              max(row['medianPairedMadChange'] for row in rows)],
                            'negativePairedMedianChange':sum(row['medianPairedMadChange'] < -1e-10 for row in rows),
                            'positivePairedMedianChange':sum(row['medianPairedMadChange'] > 1e-10 for row in rows),
                            'spanImproves':sum(row['medianPairedSpanChange'] < -1e-10 for row in rows)}
        ranks[block['rank']]={'pairs':len(pairs),'replayed':frozen,'omissions':results,'stability':stability}
    return {'independentRankReference':True,'omissionsReuseFrozenFits':True,'sectorsAndVisitsNotIndependentReplicates':True,
            'ranks':ranks,'absoluteFluxValidated':False,'nativeExecutions':0,'scientificClosure':False}


if __name__=='__main__':
    print(json.dumps(main(sys.argv[1]),sort_keys=True,allow_nan=False))
