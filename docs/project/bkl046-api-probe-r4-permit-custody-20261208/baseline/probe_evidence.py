"""Purpose-specific one-shot API-probe evidence store using original owned IO.

Existing header SessionStore has fixed H paths and header-specific generation;
it cannot truthfully claim this API probe. Reuse its exact raw fsync/readback IO
and generic archive bodies through the checked bindings. No process/UI action.
"""
import copy,hashlib,json,re,stat,threading
from pathlib import Path

W=Path('O:/dsg-shared-runtime-v3')
PYTHON_IMAGE=Path('C:/Program Files/DSG-MARS-v12-Signer/python/python.exe')
PYTHON_SHA256='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'
FIELDS=('st_dev','st_ino','st_mode','st_size','st_mtime_ns','st_ctime_ns','st_birthtime_ns','st_nlink','st_file_attributes')
def need(ok,why):
    if not ok:raise ValueError('API_PROBE_STORE_'+why)
def encoded(value):return (json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':'))+'\n').encode()
def signature(p):
    s=p.lstat();need(all(type(getattr(s,k,None)) is int for k in FIELDS),'NINE_METADATA_TYPES')
    return tuple(getattr(s,k) for k in FIELDS)
def pin(raw):return dict(sha256=hashlib.sha256(raw).hexdigest(),byteLength=len(raw))

class ProbeEvidenceStore:
    def __init__(self,primitives,evidence_tools,guard,*,runtime_python_reader=None):
        need(callable(guard),'GUARD_REQUIRED');self.primitives=primitives;self.evidence=evidence_tools;self.guard=guard
        need(runtime_python_reader is None or callable(runtime_python_reader),'QUALIFIED_RUNTIME_READER');self._runtime_reader=runtime_python_reader;self._runtime_reader_ref=runtime_python_reader
        self._actor=threading.current_thread();self._refs=(primitives,primitives.assert_current,evidence_tools,evidence_tools.assert_current,guard)
        self._write=primitives.exports['write_exclusive'];self._read=evidence_tools.read_regular;self._snapshot=evidence_tools.snapshot
        self.failed=False;self.first_error=None;self.secondary_errors=[];self.claim_attempted=False;self.retain_attempted=False;self.snapshot_attempted=False
        self.root=None;self.root_identity=None;self.records={};self.partial_writes=[];self.retained=None;self._retained=None;self.archive=None
    def _fail(self,error):
        if not self.failed:self.first_error=error
        else:self.secondary_errors.append(error)
        self.failed=True
    def _guard(self):
        need(not self.failed and threading.current_thread() is self._actor and self._runtime_reader is self._runtime_reader_ref,'ACTOR_OR_STICKY_FAILURE')
        p,check,e,ec,g=self._refs
        need(self.primitives is p and p.assert_current==check and self.evidence is e and e.assert_current==ec and self.guard is g,'ORIGINAL_BINDINGS')
        need(check() is True and ec() is True and g() is None,'CURRENT_OR_THROW')
        need(self._write is p.exports['write_exclusive'] and self._read==e.read_regular and self._snapshot==e.snapshot,'ORIGINAL_IO_METHODS')
        if self.root_identity is not None:
            s=self.root.lstat();need(stat.S_ISDIR(s.st_mode) and not s.st_file_attributes&0x400 and (s.st_dev,s.st_ino,s.st_birthtime_ns)==self.root_identity,'ROOT_IDENTITY_CHANGED')
    def claim_once(self,root,binding):
        try:
            self._guard();need(not self.claim_attempted,'CLAIM_CONSUMED');self.claim_attempted=True
            p=Path(root);need(type(root) is str and p.is_absolute() and p.is_relative_to(W) and '..' not in p.parts and re.fullmatch('[0-9a-f]{32}',p.name) is not None,'ROOT_SCOPE')
            need(type(binding) is dict and binding.get('operationRef')==p.name,'OPERATION_ROOT_BINDING')
            self.root=p
            for parent in reversed(p.parents):
                s=parent.lstat();need(stat.S_ISDIR(s.st_mode) and not s.st_file_attributes&0x400,'ROOT_PARENT_ALIAS')
            p.mkdir(exist_ok=False);s=p.lstat();self.root_identity=(s.st_dev,s.st_ino,s.st_birthtime_ns)
            self.create_once('claim.json',encoded(dict(protocol='DSG_CAL_API_PROBE_STORE_CLAIM_V1',binding=binding,retryAuthorized=False,nativeAdmissionGranted=False,powerLossDurabilityClaimed=False)))
            return self
        except BaseException as error:self._fail(error);raise
    def create_once(self,name,raw):
        try:
            self._guard();need(self.root_identity is not None,'CLAIM_REQUIRED')
            need(type(name) is str and re.fullmatch('[a-z][a-z0-9-]{0,63}\\.(json|bin|js|txt)',name) is not None,'FLAT_SLOT')
            need(name not in self.records and type(raw) is bytes and len(raw)<=16777216,'FRESH_BOUNDED_SLOT')
            p=self.root/name;attempt=dict(path=p.as_posix(),state='WRITE_ATTEMPTED');self.partial_writes.append(attempt)
            self._write(p,raw,owner=self);before=signature(p);actual=self._read(p,self.root);after=signature(p)
            need(before==after and actual==raw,'EXACT_READBACK')
            row=dict(path=p.as_posix(),signature=list(after),**pin(raw));self.records[name]=copy.deepcopy(row);attempt['state']='WRITE_FSYNC_READBACK_COMPLETED';self._guard();return copy.deepcopy(row)
        except BaseException as error:self._fail(error);raise
    def verify_created(self):
        try:
            self._guard()
            for row in self.records.values():
                p=Path(row['path']);before=signature(p);raw=self._read(p,self.root);after=signature(p)
                need(list(before)==list(after)==row['signature'] and pin(raw)=={k:row[k] for k in ('sha256','byteLength')},'CREATED_RECORD_CHANGED')
            self._guard()
        except BaseException as error:self._fail(error);raise
    def _read_source(self,p):
        if p.is_relative_to(W):return self._read(p,W)
        need(p==PYTHON_IMAGE and self._runtime_reader is not None,'ONLY_EXACT_VERIFIED_RUNTIME_SOURCE_OUTSIDE_WORK')
        raw=self._runtime_reader(p,max_bytes=1048576)
        need(type(raw) is bytes and 0<len(raw)<=1048576 and hashlib.sha256(raw).hexdigest()==PYTHON_SHA256,'EXACT_RUNTIME_SOURCE_SHA256')
        return raw
    def retain_once(self,records):
        try:
            self._guard();need(not self.retain_attempted,'RETAIN_CONSUMED');self.retain_attempted=True
            need(type(records) is list and 1<=len(records)<=160,'BOUNDED_RETAIN_ROWS');out=[];total=0;seen=set()
            for index,row in enumerate(records):
                need(type(row) is dict and set(row)=={'path','sha256','byteLength'},'EXACT_RETAIN_ROW')
                p=Path(row['path']);need(type(row['path']) is str and (p.is_relative_to(W) or p==PYTHON_IMAGE and self._runtime_reader is not None) and row['path'].casefold() not in seen,'RETAIN_SOURCE_SCOPE_OR_ALIAS');seen.add(row['path'].casefold())
                before=signature(p);raw=self._read_source(p);after=signature(p)
                need(before==after and pin(raw)=={k:row[k] for k in ('sha256','byteLength')},'RETAIN_SOURCE_CHANGED')
                total+=len(raw);need(total<=67108864,'RETAIN_BYTE_BOUND')
                saved=self.create_once('retained-'+str(index).zfill(4)+'.bin',raw)
                out.append(dict(original=dict(row,signature=list(after)),copy=saved))
            self.retained=dict(protocol='DSG_CAL_API_PRE_CLOSE_COPIES_V1',files=out,scientificAcceptance=False)
            self._retained=copy.deepcopy(self.retained);self.create_once('retention-index.json',encoded(self.retained));self.verify_retained(self.retained);return copy.deepcopy(self.retained)
        except BaseException as error:self._fail(error);raise
    def verify_retained(self,value):
        try:
            self._guard();need(self._retained is not None and value==self._retained and self.retained==self._retained,'ORIGINAL_RETAIN_INDEX')
            for pair in self._retained['files']:
                for row in pair.values():
                    p=Path(row['path']);before=signature(p);raw=self._read_source(p);after=signature(p)
                    need(list(before)==list(after)==row['signature'] and pin(raw)=={k:row[k] for k in ('sha256','byteLength')},'RETAINED_OR_ORIGINAL_CHANGED')
            self.verify_created()
        except BaseException as error:self._fail(error);raise
    def snapshot_after_exit_once(self,retained,source_bytes,external_bytes,*,verify_original_exit):
        try:
            self._guard();need(not self.snapshot_attempted and callable(verify_original_exit),'SNAPSHOT_CONSUMED_OR_NO_EXIT_CHECK');self.snapshot_attempted=True
            need(verify_original_exit() is None,'ORIGINAL_EXIT_VERIFY_OR_THROW');self.verify_retained(retained)
            self.archive=self._snapshot(self.root,source_bytes,external_bytes)
            need(verify_original_exit() is None,'ORIGINAL_EXIT_VERIFY_OR_THROW');self.verify_retained(retained);return copy.deepcopy(self.archive)
        except BaseException as error:self._fail(error);raise

if __name__=='__main__':raise RuntimeError('DEFINITIONS_ONLY_NO_NATIVE_OR_RELEASE')
