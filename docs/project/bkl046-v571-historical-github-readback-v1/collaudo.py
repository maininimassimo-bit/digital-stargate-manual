"""Offline test of the v571 delivery contract, using the real H replica as payload."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from verifica import (CAPSULE, INNER_BYTES, NAME, ZIP_BYTES, asset_record, digest, observe, pack, readback)

REPO="example-owner/example-repository"
ID=991
RELEASE=1001
ASSET=1002


class Mock:
    def __init__(self, payload, scenario):
        self.payload=payload
        self.scenario=scenario
        self.downloads=0

    def get(self,path):
        if path==f"repos/{REPO}":
            private=self.scenario!="public"
            return dict(id=ID,full_name=REPO,private=private,visibility="private" if private else "public",
                        archived=False,owner=dict(id=95))
        if path==f"repos/{REPO}/releases/{RELEASE}":
            a=dict(id=ASSET,size=ZIP_BYTES,name=NAME,state="uploaded",
                   url=f"https://api.github.com/repos/{REPO}/releases/assets/{ASSET}",
                   updated_at="stable",digest="sha256:"+CAPSULE)
            if self.scenario=="metadataChange" and self.downloads:
                a["updated_at"]="changed"
            elif self.scenario=="badAssetId":
                a["id"]+=1
            elif self.scenario=="badHeaderHash":
                a["digest"]="sha256:"+"0"*64
            assets=[a]
            if self.scenario=="duplicate":
                assets.append(copy.deepcopy(a))
            if self.scenario=="missing":
                assets=[]
            return dict(id=RELEASE,draft=False,assets=assets)
        raise AssertionError(path)

    def pages(self,path):
        if path.endswith("/collaborators"):
            return [dict(id=95,role_name="admin")]
        if path.endswith("/invitations"):
            return [dict(id=96)] if self.scenario=="audienceChange" and self.downloads else []
        if path.endswith("/keys"):
            return []
        raise AssertionError(path)

    def download(self,repo,asset,dest):
        assert repo==REPO and asset==ASSET
        self.downloads+=1
        shutil.copyfile(self.payload,dest)
        if self.scenario=="tamperedBytes":
            with dest.open("r+b") as f:
                f.seek(4096)
                data=f.read(1)
                f.seek(4096)
                f.write(bytes([data[0]^1]))


def main():
    capsule,checker,output=map(Path,sys.argv[1:])
    fingerprint=digest(pack(observe(Mock(capsule,"pass"),REPO,ID)))
    tests={
        "pass":("",1),"public":("Private destination identity",0),
        "wrongPinnedAudience":("Observed audience",0),"duplicate":("exactly one named capsule",0),
        "missing":("exactly one named capsule",0),"badAssetId":("Asset identity",0),
        "badHeaderHash":("Reported asset digest",0),"tamperedBytes":("Readback capsule bytes",1),
        "metadataChange":("Audience or asset metadata changed",1),
        "audienceChange":("Audience or asset metadata changed",1)}
    results={}
    with TemporaryDirectory(dir=output.parent) as temp:
        for scenario,(reason,downloads) in tests.items():
            api=Mock(capsule,scenario)
            receipt=Path(temp)/f"{scenario}.json"
            try:
                result=readback(api,REPO,ID,RELEASE,ASSET,
                                "0"*64 if scenario=="wrongPinnedAudience" else fingerprint,
                                checker,receipt)
            except ValueError as e:
                if not reason or reason not in str(e) or receipt.exists() or api.downloads!=downloads:
                    raise
                results[scenario]=dict(state="REJECTED_AS_EXPECTED",downloads=api.downloads)
            else:
                if reason or not receipt.is_file() or api.downloads!=downloads:
                    raise ValueError(f"Unexpected success: {scenario}")
                assert result["integrity"]["knowledgeBytes"]==INNER_BYTES
                results[scenario]=dict(state="SIMULATED_TRANSPORT_VERIFIED",downloads=api.downloads,
                    integrity=result["integrity"])
    r=dict(schema="BKL046_V571_LOCAL_READBACK_TEST_V1",tests=results,
           historicalV571Readback=False,transport="local mock with real historical capsule",
           publishedMixedCapsule=False,scienceClosures=0)
    data=pack(r)
    if output.exists():
        if output.read_bytes()!=data:
            raise ValueError("Simulated test replay differs")
    else:
        with output.open("xb") as f:
            f.write(data)
    print(len(results))


if __name__=="__main__":
    main()
