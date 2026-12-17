"""Verify historical Canon dark-pair rows using the currently pinned CRT."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys


def main(runtime,kit,vc,historical,output):
    driver=historical/'verifica.py'
    raw=driver.read_bytes()
    if sha256(raw).hexdigest()!='e247335b722bdbba284b57d697effdbf6a57d4efcb084ceded9c392179061edf':
        raise ValueError('Historical Canon driver differs')
    previous=b'2a2aef1d8ccb312edb33554e3db0ac8c158957dc3e31faf5de02b3eab340afcc'
    current=b'0f885b509a685d2bbfa652fed26b5fb31d88fbdab0a978c641d1c7b8aa460aa9'
    if raw.count(previous)!=1:
        raise ValueError('Historical runtime pin declaration differs')
    scope={'__name__':'fixture_replay'}
    exec(compile(raw.replace(previous,current),str(driver),'exec'),scope)
    scope['main'](runtime,kit,vc,historical/'protocollo.json',output)
    reference=historical/'tutti-gli-esiti.json.gz'
    source=reference.read_bytes()
    if sha256(source).hexdigest()!='27f55b72c56b33df15dba0d99871bb100f34237a8a15d3e06072897049b1ee0c':
        raise ValueError('Historical Canon records differ')
    actual=gzip.decompress((output/reference.name).read_bytes())
    if gzip.decompress(source)!=actual:
        raise ValueError('Historical Canon records did not replay')
    return {'historicalRows':len(json.loads(actual)),'recordsIdentical':True,'visualCppRuntimeSha256':current.decode()}


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:]))))
