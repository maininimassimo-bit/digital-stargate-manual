"""Bind exact existing definitions from authenticated original source buffers.

No dependency substitution, reconstructed budget, process action or file release
is performed. The caller supplies the original nine-metadata source guard and
the exact pinned descriptor. Definition bodies execute in one private stdlib
namespace. Explicit deltas show the new window for required CUA inspection
and conservatively floor the original budget deadline; arguments, ownership,
original clocks and maximum duration remain unchanged.
Unrelated scientific/portal module imports are not executed.
"""
import ast,copy,ctypes,datetime as dt,hashlib,math,os,re,signal,stat,subprocess,threading,time,types
from fractions import Fraction
from pathlib import Path
from .probe_job_process import OriginalJobProcess

def need(ok,why):
    if not ok:raise ValueError(why)

def conservative_deadline(origin,seconds):
    need(type(origin) in (int,float) and math.isfinite(origin) and 0<=origin<=2**40 and type(seconds) is int and 1<=seconds<=14400,'BOUNDED_CONSERVATIVE_DEADLINE')
    exact=Fraction(origin)+seconds;deadline=float(exact)
    if Fraction(deadline)>exact:deadline=math.nextafter(deadline,-math.inf)
    need(Fraction(origin)<Fraction(deadline)<=exact<Fraction(math.nextafter(deadline,math.inf)),'EXACT_DEADLINE_FLOOR_NO_EXTENSION')
    return deadline

EXPECTED=(('primitive:broker',('ProtocolError','require')),('primitive:paths',('safe_path',)),
          ('primitive:budget',('_monotonic','_wall','LiveNativeBudget')),
          ('primitive:scoped-budget',('duration_limit','LiveScopedNativeBudget')),
          ('primitive:held-process',('_FileTime','_WindowsProcessQueries','HeldNativeProcess')),
          ('primitive:read-locks',('_FileInfo','_WindowsFiles','NativeReadLocks')),
          ('primitive:spawn',('_spawn_native',)),
          ('primitive:failure-carrier',('error_record','OwnedOperationFailure')),
          ('primitive:owned-io',('OwnedIOFailure','run_owned_resource','write_exclusive','read_once','directory_names_once')),
          ('primitive:retention',('RetentionGuard',)))

def make_primitives(guard,rows):
    need(type(rows) is list and len(rows)==10,'EXACT_PROBE_PRIMITIVE_SOURCES')
    current=guard.assert_current;raw_method=guard.raw;row_method=guard.row
    need(current() is True,'ORIGINAL_SOURCE_GUARD_REQUIRED')
    rows=copy.deepcopy(rows);image=copy.deepcopy(rows)
    need(tuple((r['name'],tuple(r['definitions'])) for r in rows)==EXPECTED,'EXACT_REUSED_DEFINITION_SET')
    namespace=dict(__name__='_dsg_api_probe_private_primitives',__builtins__=__builtins__,
                   copy=copy,ctypes=ctypes,dt=dt,hashlib=hashlib,math=math,os=os,re=re,signal=signal,
                   stat=stat,subprocess=subprocess,threading=threading,time=time,types=types,Path=Path)
    namespace['_conservative_deadline']=conservative_deadline
    namespace['OriginalJobProcess']=OriginalJobProcess
    originals={'_conservative_deadline':conservative_deadline,'OriginalJobProcess':OriginalJobProcess};contexts=[];definitions=[]
    for row in rows:
        need(type(row) is dict and set(row)=={'name','path','sha256','byteLength','definitions'},'CLOSED_PRIMITIVE_SOURCE_ROW')
        actual=row_method(row['name']);need(all(actual[k]==row[k] for k in ('sha256','byteLength')) and Path(actual['path'])==Path(row['path']),'ORIGINAL_PRIMITIVE_SOURCE_ROW')
        raw=raw_method(row['name']);need(type(raw) is bytes and len(raw)==row['byteLength'] and hashlib.sha256(raw).hexdigest()==row['sha256'],'EXACT_PRIMITIVE_SOURCE_BYTES')
        source=raw.decode('utf-8');tree=ast.parse(source,row['path']);nodes={n.name:n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))}
        need(type(row['definitions']) is list and all(type(n) is str and n in nodes and n not in originals for n in row['definitions']),'UNIQUE_EXACT_PRIMITIVE_DEFINITIONS')
        for name in row['definitions']:
            node=nodes[name];body=ast.get_source_segment(source,node);need(body is not None,'EXACT_PRIMITIVE_DEFINITION_SPAN')
            isolated=ast.parse(body);need(ast.dump(isolated.body[0],include_attributes=False)==ast.dump(node,include_attributes=False),'UNCHANGED_PRIMITIVE_AST_BODY')
            original_body=body;delta=None
            if name=='_spawn_native':
                old='startup.wShowWindow=subprocess.SW_HIDE';new='startup.wShowWindow=1'
                need(body.count(old)==1,'EXACT_ORIGINAL_NATIVE_WINDOW_POLICY')
                body=body.replace(old,new,1);need(body.replace(new,old,1)==original_body,'NATIVE_WINDOW_DELTA_EXACT_INVERSE')
                delta=dict(old=old,new=new,purpose='SW_SHOWNORMAL=1: visible isolated native window for required CUA observation; no activation or window-identity authority inferred.')
            elif name=='HeldNativeProcess':
                old="type(process) is subprocess.Popen, 'HELD_PROCESS_POPEN_REQUIRED'"
                new="type(process) is OriginalJobProcess, 'HELD_PROCESS_JOB_HANDLE_REQUIRED'"
                need(body.count(old)==1,'EXACT_ORIGINAL_PROCESS_TYPE_BOUNDARY')
                body=body.replace(old,new,1)
                need(body.replace(new,old,1)==original_body,'ORIGINAL_PROCESS_TYPE_DELTA_EXACT_INVERSE')
                delta=dict(old=old,new=new,purpose='Keep Win32 identity and observations; accept only the owned original job-backed process handle.')
            elif name=='LiveScopedNativeBudget':
                old="self._origin=_monotonic(monotonic());self._deadline=self._origin+seconds\n        require(self._deadline-self._origin==seconds,'NATIVE_BUDGET_PRECISION')"
                new="self._origin=_monotonic(monotonic());self._deadline=_conservative_deadline(self._origin,seconds)\n        require(self._origin<self._deadline and self._deadline-self._origin<=seconds,'NATIVE_BUDGET_PRECISION')"
                need(body.count(old)==1,'EXACT_ORIGINAL_BUDGET_DEADLINE_POLICY')
                body=body.replace(old,new,1);need(body.replace(new,old,1)==original_body,'CONSERVATIVE_BUDGET_DELTA_EXACT_INVERSE')
                delta=dict(old=old,new=new,purpose='Keep original clocks/origin and maximum duration; floor the deadline with an exact rational comparison, never extend it or reset expiry.')
            code=compile(body,row['path']+':'+name,'exec',dont_inherit=True);context=dict(name=name,source=row,sourceBody=body,originalSourceBody=original_body,code=code)
            contexts.append(context);exec(code,namespace);value=namespace[name];originals[name]=value
            definitions.append(dict(name=name,sourcePath=row['path'],sourceSha256=row['sha256'],bodySha256=hashlib.sha256(body.encode()).hexdigest(),originalBodySha256=hashlib.sha256(original_body.encode()).hexdigest(),astBodyUnchanged=delta is None,declaredDelta=delta))
    exported=('LiveScopedNativeBudget','HeldNativeProcess','NativeReadLocks','_spawn_native','OwnedOperationFailure','run_owned_resource','write_exclusive','read_once','directory_names_once','RetentionGuard')
    need(all(k in originals for k in exported),'COMPLETE_REUSED_PROBE_PRIMITIVES')
    raw_originals={row['name']:raw_method(row['name']) for row in rows}
    functions=[];class_functions=[]
    for name,value in originals.items():
        if isinstance(value,types.FunctionType):functions.append((value,value.__code__,value.__defaults__,copy.copy(value.__kwdefaults__)))
        elif isinstance(value,type):
            for attribute,method in value.__dict__.items():
                if isinstance(method,types.FunctionType):class_functions.append((value,attribute,method,method.__code__))
    class BoundPrimitives:
        def __init__(self):
            self.failed=False;self.first_error=None;self._actor=threading.current_thread();self.exports=types.MappingProxyType({k:originals[k] for k in exported})
            self.definitions=tuple(types.MappingProxyType(r) for r in definitions);self.contexts=contexts
        def assert_current(self):
            try:
                need(not self.failed and threading.current_thread() is self._actor and rows==image,'ORIGINAL_PRIMITIVE_BINDING_ACTOR_AND_DESCRIPTOR')
                need(guard.assert_current==current and guard.raw==raw_method and guard.row==row_method,'ORIGINAL_PRIMITIVE_SOURCE_GUARD_METHODS')
                need(current() is True,'ORIGINAL_PRIMITIVE_GUARD_CURRENT')
                for row in rows:need(raw_method(row['name'])==raw_originals[row['name']],'ORIGINAL_PRIMITIVE_BUFFERS')
                for name,value in originals.items():need(namespace[name] is value,'ORIGINAL_PRIVATE_PRIMITIVE_DEFINITION')
                for function,code,defaults,keywords in functions:need(function.__code__ is code and function.__defaults__ is defaults and function.__kwdefaults__==keywords,'ORIGINAL_PRIVATE_FUNCTION_BODY_AND_DEFAULTS')
                for cls,name,function,code in class_functions:need(cls.__dict__[name] is function and function.__code__ is code,'ORIGINAL_PRIVATE_CLASS_FUNCTION_BODY')
                need(all(self.exports[name] is originals[name] for name in exported),'ORIGINAL_EXPORTED_PRIMITIVE_REFERENCES')
                return True
            except BaseException as error:
                if not self.failed:self.first_error=error
                self.failed=True;raise
    bound=BoundPrimitives();bound.assert_current();return bound

if __name__=='__main__':raise RuntimeError('DEFINITIONS_ONLY_NO_PARENT_OR_AUTHORITY')
