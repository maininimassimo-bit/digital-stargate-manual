"""Read and retain exact coordinator files that a reviewed forward update replaces."""

from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import runpy
import sys
import winreg


BEFORE={
    'CURRENT.json':'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd',
    'MANIFEST-R4.json':'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    'coordinator.py':'d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335',
    'original-parent-adapter.cjs':'2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2',
}
PROPOSAL='f9a0228051bd527dd70aba0fd18e7d82cf124a2f7667b159f0bad3ca5663c445'
SUBJECT='83e9af4fb0dd0ff27ca2a8cfdb0c551fad388df6ee30a7af6cc51c0f509dd489'
MANIFEST='c6cde5891d9f572f613f9d98120551f1d407676e427f451db8fdf4b11ef862b0'


def sha(raw):
    return sha256(raw).hexdigest()


def pinned(file,digest):
    raw=file.read_bytes()
    if sha(raw)!=digest:
        raise ValueError(f'Candidate differs: {file.name}')
    return raw


def machine_binding():
    try:
        access=winreg.KEY_QUERY_VALUE|winreg.KEY_WOW64_64KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\DigitalStarGate\PixInsight\R4',0,access) as key:
            value,kind=winreg.QueryValueEx(key,'RegistryIdentity')
    except FileNotFoundError:
        return {'present':False}
    return {'present':True,'registryType':kind,'sha256':sha(value.encode('utf-8')) if isinstance(value,str) else None}


def main(candidate,output):
    output=output.resolve()
    workspace=Path(__file__).resolve().parent
    if output.parent!=workspace or output.name not in {'originali','replica'}:
        raise ValueError('Capture output must stay in the local dossier')
    current=json.loads(pinned(candidate/'CURRENT.proposto.json',PROPOSAL))
    expected=json.loads(pinned(candidate/'COMMON-SUBJECT.proposto.json',SUBJECT))['fileSha256']
    if len(expected)!=17 or 'CURRENT.json' in expected or current['manifestSha256']!=MANIFEST:
        raise ValueError('Unexpected publication scope')
    payload=candidate/'pacchetto'
    for leaf,digest in expected.items():
        relative=PurePosixPath(leaf)
        if relative.is_absolute() or '..' in relative.parts or relative.parts[0]=='state':
            raise ValueError('Artifact outside the publication scope')
        pinned(payload.joinpath(*relative.parts),digest)
    pinned(candidate/'MANIFEST-R4.proposto.json',MANIFEST)
    windows=runpy.run_path(str(payload/'coordinator.py'))
    policy=runpy.run_path(str(payload/'registry_binding.py'))
    state=policy['CANONICAL']
    if state!=Path(current['sharedState']) or str(state.parent)!=current['root']:
        raise ValueError('Canonical destination differs')
    files=windows['WindowsFiles']()
    encode_id=windows['identity_record']

    def observe():
        chain,lock_id=policy['identity_fields'](files,state,windows)
        with files.directory(Path('O:/dsg-shared-r4-permanent-v3')) as handle:
            archive_id=files.identity(handle)
        observed={'protocol':'DSG_R4_ARCHIVE_OBSERVER_V1','stateIds':list(map(encode_id,chain)),
                  'lockId':encode_id(lock_id),'archiveId':encode_id(archive_id)}
        if observed!=current['archiveObserver']:
            raise ValueError('Physical registry/lock/archive identities drifted')
        return observed

    def read_stable(path):
        with files.reader(path) as (handle,stream):
            def meta():
                basic=files.info(handle,0,windows['BasicInfo'])
                standard=files.info(handle,1,windows['StandardInfo'])
                if (basic.attributes&0x410 or standard.directory or standard.delete_pending or
                        standard.links!=1 or not 0<standard.size<=1048576):
                    raise ValueError(f'Unexpected file type or size: {path.name}')
                return files.identity(handle),basic.creation,basic.write,basic.change,basic.attributes,standard.size
            before=meta()
            raw=stream.read(before[-1]+1)
            if len(raw)!=before[-1] or meta()!=before:
                raise ValueError(f'File changed during capture: {path.name}')
            return raw

    def read_old(leaf):
        raw=read_stable(state.parent/leaf)
        if sha(raw)!=BEFORE[leaf]:
            raise ValueError(f'Installed predecessor changed: {leaf}')
        return raw

    identities=observe()
    checkpoint={leaf:read_old(leaf) for leaf in BEFORE}
    rows=[]
    for leaf,digest in {**expected,'MANIFEST-R4.json':MANIFEST}.items():
        path=state.parent.joinpath(*PurePosixPath(leaf).parts)
        try:
            before=read_stable(path)
        except OSError as error:
            if getattr(error,'winerror',None) not in {2,3}:
                raise
            previous=None
        else:
            previous=sha(before)
        if known:=BEFORE.get(leaf):
            if previous!=known:
                raise ValueError(f'Predecessor differs during inventory: {leaf}')
        elif previous not in {None,digest}:
            raise ValueError(f'Unreviewed collision: {leaf}')
        rows.append({'relativePath':leaf,'beforeSha256':previous,'candidateSha256':digest,
                     'status':'missing' if previous is None else 'identical' if previous==digest else 'replace'})
    if observe()!=identities or any(raw!=read_old(leaf) for leaf,raw in checkpoint.items()):
        raise ValueError('Installed baseline changed during capture')
    try:
        (state/'active.json').lstat()
    except FileNotFoundError:
        active=False
    else:
        active=True
    report={'subjectSha256':SUBJECT,'proposalSha256':PROPOSAL,'identitiesVerified':True,
            'previousFiles':{leaf:{'sha256':sha(raw),'byteLength':len(raw)} for leaf,raw in checkpoint.items()},
            'publicationInventory':rows,'machineRegistryIdentity':machine_binding(),
            'activeRecordPresent':active,'canonicalFilesWritten':False,
            'deploymentAuthorized':False,'admissionRequested':False}
    output.mkdir()
    for leaf,raw in checkpoint.items():
        with (output/leaf).open('xb') as stream:
            stream.write(raw)
    return report


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,allow_nan=False))
