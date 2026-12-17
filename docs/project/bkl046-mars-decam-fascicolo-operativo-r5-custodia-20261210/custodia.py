"""Create and measure separately owned DECam enrollment and action records."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess


NAMES=("launcher-enrolled-r5","operator-actions-r5")
SID=re.compile(r"S-1-(?:5-32-544|5-21-(?:[0-9]+-){3}[0-9]+|5-80-(?:[0-9]+-){4}[0-9]+)")
NODE=Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
NODE_PIN="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def descriptor(owner,writer,reader,deployment,*,acquisitions):
    principals=(owner,writer,reader,deployment)
    need(all(SID.fullmatch(value) for value in principals) and len(set(principals))==4,
         "DECAM_R5_CUSTODY_PRINCIPALS")
    # Directory writers can add files and read metadata. They cannot create
    # subdirectories, remove entries, change permissions or take ownership.
    # OWNER RIGHTS prevents a record's creator from relying on implicit WRITE_DAC.
    deployment_access=(f"(A;OICI;0x1200a9;;;{deployment})" if acquisitions
                       else f"(A;;0x1200a0;;;{deployment})")
    return (f"O:{owner}D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;{owner})"
            f"(A;;0x1200ab;;;{writer})(A;OIIO;0x12019f;;;{writer})"
            f"(A;OICI;0x1200a9;;;{reader})(A;OIIO;0x12019f;;;S-1-3-4)"
            +deployment_access)


def check_shape(path):
    info=path.lstat()
    need(stat.S_ISDIR(info.st_mode) and not info.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
         and path.resolve(strict=True)==path and info.st_ino>0, "DECAM_R5_CUSTODY_DIRECTORY")
    return info


def node_identities(output,names=NAMES):
    need(NODE.resolve(strict=True)==NODE and sha256(NODE.read_bytes()).hexdigest()==NODE_PIN,
         "DECAM_R5_CUSTODY_NODE")
    source="""const fs=require('node:fs'); console.log(JSON.stringify(process.argv.slice(1).map(file=>{
        const info=fs.lstatSync(file,{bigint:true});
        if(!info.isDirectory()||info.isSymbolicLink())throw Error('invalid directory');
        return [info.dev,info.ino,info.birthtimeNs].map(String).join(':');
    })));"""
    environment={key:value for key,value in os.environ.items() if not key.upper().startswith("NODE_")}
    read=subprocess.run([NODE,"-e",source,*(output/name for name in names)],env=environment,
                        capture_output=True,timeout=8,check=False)
    need(read.returncode==0 and 0<len(read.stdout)<=512,"DECAM_R5_CUSTODY_NODE_READ")
    rows=json.loads(read.stdout)
    need(type(rows) is list and len(rows)==len(names) and
         all(type(row) is str and re.fullmatch(r"[0-9]+:[0-9]+:[0-9]+",row) for row in rows),
         "DECAM_R5_CUSTODY_NODE_READ")
    return dict(zip(names,rows,strict=True))


def exact_identity(info,observed):
    device,inode,birth=info
    native_device,native_inode,native_birth=tuple(map(int,observed.split(":")))
    # Windows stat can report either width of the same volume serial.
    same_volume=(device==native_device or min(device,native_device)==(max(device,native_device)&0xffffffff))
    need(same_volume and (inode,birth)==(native_inode,native_birth),"DECAM_R5_CUSTODY_RUNTIME_MISMATCH")
    return {"node":observed,"python":f"{device}:{inode}:{birth}"}


def issuance_identity(path):
    before=check_shape(path)
    observed=node_identities(path.parent,(path.name,))[path.name]
    after=check_shape(path)
    fields=lambda info:(info.st_dev,info.st_ino,info.st_birthtime_ns)
    need(fields(before)==fields(after),"DECAM_R5_CUSTODY_ISSUANCE_DRIFT")
    return exact_identity(fields(after),observed)


def verify(output,*,owner,launcher,operator,deployment,ship,helper,api):
    identities={}
    layouts=zip(NAMES,((launcher,operator),(operator,launcher)),strict=True)
    with ExitStack() as stack:
        _,confirm_parent=stack.enter_context(ship["retained"](output))
        volume=check_shape(output).st_dev
        confirmations=[]
        for name,(writer,reader) in layouts:
            path=output/name
            handle,confirm=stack.enter_context(ship["retained"](path))
            protection=descriptor(owner,writer,reader,deployment,acquisitions=name==NAMES[0])
            helper["verify_acl"](handle,protection,api)
            info=check_shape(path)
            need(info.st_dev==volume,"DECAM_R5_CUSTODY_VOLUME")
            identities[name]=(info.st_dev,info.st_ino,info.st_birthtime_ns)
            confirmations.append(confirm)
        need(len(set(identities.values()))==2,"DECAM_R5_CUSTODY_DISTINCT")
        observed=node_identities(output)
        answer={}
        for name,info in identities.items():
            answer[name]=exact_identity(info,observed[name])
        for confirm in confirmations:
            confirm()
        confirm_parent()
    return answer


def create(output,*,owner,launcher,operator,deployment,ship,helper,api,check):
    with ship["retained"](output) as (_,confirm):
        for name,(writer,reader) in zip(NAMES,((launcher,operator),(operator,launcher)),strict=True):
            check()
            confirm()
            protection=descriptor(owner,writer,reader,deployment,acquisitions=name==NAMES[0])
            helper["create"](output/name,protection,api)
        return verify(output,owner=owner,launcher=launcher,operator=operator,deployment=deployment,
                      ship=ship,helper=helper,api=api)
