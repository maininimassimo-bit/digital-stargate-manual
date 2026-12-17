from hashlib import sha256
from pathlib import Path
import sys

ROOT=Path(__file__).parent
PREDECESSOR=Path("O:/BKL046-API-probe-R4-Launcher-Persistente-R18-20261208")
FILES={
    "collauda.cjs": "965b6d7857f4dbf7350f2c47b159962084b2ed9f380d524d861faae4592b6be2",
    "coordinator_authority.cjs": "55ac09039d75287b7d8b8a29658b16b1b597b9d7f4ce601c6e5b40f3a00f1cb9",
    "persistent_launcher.cjs": "5155c4ced9ec98b0a1edc0a601f05ecfa259d0e313215e5fdf6860f16be4b106",
    "probe_common_owner_r3.cjs": "2e45627eaa6aed8bdba97fd9e01c75099a933d10307040432fb983ab7b2a5167",
    "probe_root_operator_r3.cjs": "2a2b0837c9f68e4d79e98c37c81975838d496f0a401a4b301f89fa6cc5d18065",
    "protected_entry.cjs": "7e9c89171effaf6c5c84301778bba20f512b9c6e60683f6a23ce6466dfa54d42",
    "review_authority.cjs": "41b12ae96d94c8cbfd5cd8cdf090f2ddf1612e43e706ea609b38f9bc70ef059e",
    "reviewed_probe_package.cjs": "384feb0c67de841f4ab96edc527d95bb7addec7b69e48dd9f4513fb599a12dfd",
}


def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError(f"SOURCE_LAYOUT: {old}")
    return source.replace(old,new)


def main(output):
    content={}
    for name,pin in FILES.items():
        raw=(PREDECESSOR/name).read_bytes()
        if sha256(raw).hexdigest()!=pin:
            raise ValueError(f"PREDECESSOR_PIN: {name}")
        content[name]=raw
    src=content["coordinator_authority.cjs"].decode("utf-8")
    src=once(src,"startOriginal({...parameters,lockPin:lock})","startOriginal({...parameters,launchCustody:true,lockPin:lock})")
    content["coordinator_authority.cjs"]=src.encode("utf-8")
    test=content["collauda.cjs"].decode("utf-8")
    test=once(test,"const guardianPin=","const commonCandidate='O:/BKL046-API-probe-R4-Soggetto-Comune-R18-R2-20261208/';\nconst guardianPin=")
    test=once(test,"5823caca7445efaff4475b40991f313296e6448dba28ac29b3d444e15404bea7",
                   "baf39b4ed836641f29482d3a213be03e24da577a1098fc7a56d1789871d7411e")
    test=once(test,"readPinned(handoffRoot+'guardian-with-handoff.py',guardianPin)",
                   "readPinned(commonCandidate+'coordinator.py',guardianPin)")
    test=once(test,"readPinned(handoffRoot+'original-parent-adapter-candidate.cjs',adapterPin)",
                   "readPinned(commonCandidate+'original-parent-adapter.cjs',adapterPin)")
    test=once(test,"readPinned(handoffRoot+'handoff.cjs',handoffPin)",
                   "readPinned(commonCandidate+'handoff.cjs',handoffPin)")
    test=once(test,"guardian,handoffRoot+'guardian-with-handoff.py',",
                   "guardian,commonCandidate+'coordinator.py',")
    test=once(test,"BKL046_R18_PERSISTENT_LAUNCHER_NTFS_V1","BKL046_R18_PERSISTENT_COMMON_OPT_IN_NTFS_V1")
    test=once(test,"        fixtureDescriptorOverlay:true,reviewKeysEphemeral:true,productionPolicyInstalled:false,",
                   "        commonAdapterSha256:adapterPin,guardianSha256:guardianPin,\n        fixtureDescriptorOverlay:true,reviewKeysEphemeral:true,productionPolicyInstalled:false,")
    content["collauda.cjs"]=test.encode("utf-8")
    output.mkdir()
    for name,raw in content.items():
        (output/name).write_bytes(raw)


if __name__=="__main__":
    main(Path(sys.argv[1]))
