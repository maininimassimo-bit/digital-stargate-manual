"""Candidate explicit-cleanup bounded post-exit archive. No native/shared-state entry.
Memory ZIP construction isolates ZIP writes from raw exclusive filesystem writes.
All project-owned resource actions/cleanup preserve explicit errors without retry.
"""
from pathlib import Path
import os,stat,json,hashlib,zipfile,io
from h002_fresh_header_owned_resource_io_candidate_h_v1 import run_owned_resource,write_exclusive,read_once,directory_names_once
DEVICE=6106497437074123302
SHA=lambda b:hashlib.sha256(b).hexdigest()
def read_regular(path,root,*,limit=16777216):
 p=Path(path);root=Path(root)
 if not p.is_relative_to(root):raise ValueError('ARCHIVE_PATH_OUTSIDE_ROOT')
 for part in p.parts[1:]:
  if part in ('.','..') or part.endswith((' ','.')) or any(c in part for c in ':<>"|?*') or any(ord(c)<32 for c in part):raise ValueError('ARCHIVE_AMBIGUOUS_PATH_REFUSED')
 for parent in reversed((p,*p.parents)):
  st=parent.lstat()
  if getattr(st,'st_file_attributes',0)&0x400:raise ValueError('ARCHIVE_REPARSE_REFUSED')
 info=p.lstat()
 if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>limit or info.st_dev!=DEVICE:raise ValueError('ARCHIVE_NONREGULAR_LINKED_OVERSIZED_OR_WRONG_DEVICE')
 data=read_once(p,limit+1)
 after=p.stat()
 if len(data)>limit or (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns) or len(data)!=info.st_size:raise ValueError('ARCHIVE_FILE_CHANGED_OR_TOO_LARGE')
 return data

def snapshot(root,source_bytes,external_bytes):
 root=Path(root);capsule=root.with_name(root.name+'-prefinal-capsule-h-v1')
 if root.stat().st_dev!=DEVICE or getattr(root.lstat(),'st_file_attributes',0)&0x400:raise ValueError('ARCHIVE_ROOT_WRONG')
 capsule.mkdir(exist_ok=False);entries={};total=0;pending=[root];object_count=0
 while pending:
  folder=pending.pop()
  for name in directory_names_once(folder,4096):
   object_count+=1
   if object_count>4096:raise ValueError('ARCHIVE_ENTRY_BUDGET_EXHAUSTED')
   p=folder/name;st=p.lstat()
   if getattr(st,'st_file_attributes',0)&0x400:raise ValueError('ARCHIVE_REPARSE_REFUSED')
   if stat.S_ISDIR(st.st_mode):pending.append(p);continue
   data=read_regular(p,root);name='operation/'+p.relative_to(root).as_posix();entries[name]=data;total+=len(data)
   if len(entries)>4096 or total>268435456:raise ValueError('ARCHIVE_BUDGET_EXHAUSTED')
 for folder,records in (('control-source',source_bytes),('external-source',external_bytes)):
  for name,data in records.items():
   if Path(name).name!=name or '/' in name or '\\' in name:raise ValueError('FLAT_CONTROL_SOURCE_REQUIRED')
   if type(data) is not bytes:raise TypeError('CONTROL_SOURCE_BYTES_REQUIRED')
   entries[folder+'/'+name]=data;total+=len(data)
   if len(entries)>4096 or total>268435456:raise ValueError('ARCHIVE_BUDGET_EXHAUSTED')
 manifest={'schema':'BKL046_HEADER_PREFINAL_OPERATION_SNAPSHOT_V1','files':[{'path':n,'bytes':len(b),'sha256':SHA(b)} for n,b in sorted(entries.items())],'scope':'Operation and frozen control bytes before final-accounting.json. Final accounting and this capsule metadata are causal outer records, not inside this ZIP.','scientificClosures':0}
 manifest_raw=json.dumps(manifest,sort_keys=True,allow_nan=False).encode()
 def encode_zip(buffer):
  def write_members(z):
   for name,data in sorted(entries.items()):z.writestr(name,data)
   z.writestr('CAPSULE-MANIFEST.json',manifest_raw)
  run_owned_resource(lambda:zipfile.ZipFile(buffer,'w',compression=zipfile.ZIP_DEFLATED),write_members,'OWN_MEMORY_ZIP_BUILD',{'kind':'ZipFile','mode':'w','filesystemHandleOwnedByZip':False})
  return buffer.getvalue()
 zipraw=run_owned_resource(lambda:io.BytesIO(),encode_zip,'OWN_MEMORY_ZIP_BUFFER',{'kind':'BytesIO','mode':'build'})
 archive=capsule/'operation-prefinal.zip';write_exclusive(archive,zipraw)
 recovered=capsule/'recovered';recovered.mkdir()
 def extract_zip(z):
  if z.namelist()!=sorted(entries)+['CAPSULE-MANIFEST.json']:raise ValueError('ARCHIVE_MEMBER_SET_WRONG')
  for row in manifest['files']:
   name=row['path'];data=z.read(name)
   if len(data)!=row['bytes'] or SHA(data)!=row['sha256'] or data!=entries[name]:raise ValueError('ARCHIVE_RECOVERED_BYTES_WRONG')
   target=recovered/name
   if not target.resolve().is_relative_to(recovered.resolve()):raise ValueError('ARCHIVE_EXTRACTION_TRAVERSAL')
   target.parent.mkdir(parents=True,exist_ok=True);write_exclusive(target,data)
   if read_regular(target,recovered)!=data:raise ValueError('ARCHIVE_DISK_RECOVERY_WRONG')
  write_exclusive(recovered/'CAPSULE-MANIFEST.json',z.read('CAPSULE-MANIFEST.json'))
 def read_zip(buffer):return run_owned_resource(lambda:zipfile.ZipFile(buffer,'r'),extract_zip,'OWN_MEMORY_ZIP_READ',{'kind':'ZipFile','mode':'r','filesystemHandleOwnedByZip':False})
 run_owned_resource(lambda:io.BytesIO(read_regular(archive,capsule,limit=268435456)),read_zip,'OWN_MEMORY_ZIP_READ_BUFFER',{'kind':'BytesIO','mode':'read'})
 for name,data in entries.items():
  if name.startswith('operation/') and read_regular(root/name[len('operation/'):],root)!=data:raise ValueError('SOURCE_CHANGED_DURING_ARCHIVE')
 proof={'status':'PREFINAL_OPERATION_SNAPSHOT_RECOVERED_IDENTICALLY','sourceFiles':len(entries),'zipBytes':archive.stat().st_size,'zipSha256':SHA(read_regular(archive,capsule,limit=268435456)),'allRecoveredBytesIdentical':True,'capsule':str(capsule),'operationFinalAccountingIncluded':False,'osOrPowerLossDurabilityClaimed':False,'scientificClosures':0}
 write_exclusive(capsule/'verification.json',json.dumps(proof,indent=2).encode())
 return proof
