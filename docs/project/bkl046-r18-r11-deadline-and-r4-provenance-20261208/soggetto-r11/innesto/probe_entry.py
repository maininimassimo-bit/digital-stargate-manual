"""Pure CRLF .js builder. No filesystem write, process, admission or UI action.

Source hashes are supplied by the future source-bound parent, not authenticated
by this function. It must keep original source/entry locks and original budget.
"""
import hashlib,json,re,secrets,threading
from hashlib import sha256
from pathlib import Path

ROLES=('statistics','uint16-frame','pair-statistics','adapter','compatibility-probe','owner')

def need(ok,why):
    if not ok:raise ValueError('API_PROBE_ENTRY_'+why)

TAIL=r'''
(function(){
   function need(ok,why){if(!ok)throw Error('CAL_API_ENTRY_'+why);}
   var cfg=__CONFIG__,started=Date.now(),lastWall=started,lastMono=0,timer=new ElapsedTime,failed=false,firstError=null;
   var available=Math.min(cfg.maximumSeconds,(cfg.deadlineEpochMilliseconds-started)/1000);
   function guard(){
      if(failed)throw firstError;
      try{
         var now=Date.now(),elapsed=timer.value;
         need(typeof now==='number' && isFinite(now) && now>=lastWall && typeof elapsed==='number' && isFinite(elapsed) && elapsed>=lastMono,'CLOCK');
         lastWall=now;lastMono=elapsed;
         need(available>0 && elapsed<available && now<cfg.deadlineEpochMilliseconds,'DEADLINE');
         need(!File.exists(cfg.root+'/cancel.json'),'CANCELLED');
      }catch(error){failed=true;firstError=error;throw error;}
   }
   var receiptPath=cfg.root+'/probe-receipt.json',writeAttempted=false;
   function writeReceipt(text){
      guard();need(!writeAttempted,'WRITE_CONSUMED');writeAttempted=true;
      need(!File.exists(receiptPath),'RECEIPT_ALREADY_EXISTS');
      var expected=ByteArray.stringToUTF8(text);
      need(expected.length>0 && expected.length<=65536,'RECEIPT_BOUND');
      var io=DSGCalibrationApiProbeOwnedIO;
      io.context.receiptPath=receiptPath;
      try {
         // No atomic-create/fsync claim. Any throwing external effect is held.
         io.context.phase='WRITE';io.writeAttempted=true;
         File.writeTextFile(receiptPath,text);io.writeReturned=true;guard();
         io.context.phase='CONSTRUCT';io.constructorAttempted=true;
         io.fileOwner=new File;io.ownerCreated=true;
         io.context.phase='OPEN';io.openAttempted=true;
         io.fileOwner.openForReading(receiptPath);io.openReturned=true;
         io.context.phase='READBACK';var size=io.fileOwner.size;
         need(size===expected.length,'READBACK_SIZE');var raw=io.fileOwner.read(15,size);
         need(raw.length===size && io.fileOwner.size===size,'READBACK_CHANGED');
         need(new CryptographicHash(256).hash(raw).toHex()===new CryptographicHash(256).hash(expected).toHex(),'READBACK_HASH');
         guard();
      } catch(error) {io.primaryPresent=true;io.primaryError=error;}
      finally {
         // Exactly one close attempt on this same owner after any attempted
         // open. Do not query isOpen or infer success from a later getter.
         if(io.ownerCreated && io.openAttempted) {
            io.closeAttempted=true;
            try {io.fileOwner.close();io.closeReturned=true;}
            catch(cleanupError) {io.cleanupPresent=true;io.cleanupError=cleanupError;}
         }
      }
      io.state=io.writeReturned && io.ownerCreated && io.openReturned && io.closeReturned && !io.cleanupPresent?'COMPLETED':'UNCERTAIN';
      if(io.primaryPresent || io.cleanupPresent) {
         var failure=new Error('CAL_API_RECEIPT_OWNED_IO_FAILURE');
         // Preserve exact original values (including null/undefined/primitives),
         // owner and context. The carrier and global refer to the SAME objects.
         failure.ownedIO=io;io.failure=failure;throw failure;
      }
   }
   guard();
   var result=DSGCalibrationApiProbeOwner({CryptographicHash:CryptographicHash,ByteArray:ByteArray,
      runtime:{major:CoreApplication.versionMajor,minor:CoreApplication.versionMinor,
               release:CoreApplication.versionRelease,build:CoreApplication.versionBuild}},cfg.binding,guard,writeReceipt);
   guard();console.writeln('DSG_CAL_API_PROBE_TERMINAL '+result.state);
})();
'''


DIAGNOSTIC_TAIL=r"""
} catch(originalError) {
   // A distinct console diagnostic, never a fabricated probe receipt. Preserve
   // and rethrow the same carrier/original error; no writer or measurement is retried.
   try {
      function describe(error) {
         var observable=error!==null && error!==undefined;
         return {name:observable && typeof error.name==='string'?error.name:'UNKNOWN',
            message:observable && typeof error.message==='string'?error.message:String(error),
            stack:observable && typeof error.stack==='string'?error.stack:null};
      }
      var io=DSGCalibrationApiProbeOwnedIO;
      // A failed write/constructor before state assignment stays UNCERTAIN.
      if(io.writeAttempted && io.state!=='COMPLETED')io.state='UNCERTAIN';
      var flags={writeAttempted:io.writeAttempted,writeReturned:io.writeReturned,
         constructorAttempted:io.constructorAttempted,ownerCreated:io.ownerCreated,
         openAttempted:io.openAttempted,openReturned:io.openReturned,
         closeAttempted:io.closeAttempted,closeReturned:io.closeReturned};
      var diagnostic={protocol:'DSG_CAL_API_NATIVE_DIAGNOSTIC_V2',binding:__BINDING__,error:describe(originalError),
         ownedIO:{state:io.state,context:io.context,flags:flags,primaryPresent:io.primaryPresent,
            primary:io.primaryPresent?describe(io.primaryError):null,cleanupPresent:io.cleanupPresent,
            cleanup:io.cleanupPresent?describe(io.cleanupError):null},
         realAstronomicalPixelsRead:false,scientificValidation:'NOT_VALIDATED',qualifiedControls:0};
      var diagnosticText=JSON.stringify(diagnostic);
      if(diagnosticText.length>0 && diagnosticText.length<=65536)
         console.writeln('DSG_CAL_API_PROBE_DIAGNOSTIC_ABORT '+diagnosticText);
   } catch(diagnosticObservationError) {}
   throw originalError;
}
})();
"""

def render_entry(sources,binding,root,*,deadline_epoch_milliseconds,maximum_seconds):
    need(type(binding) is dict and set(binding)=={'operationRef','sessionNonce','planSha256','implementationSha256'},'BINDING')
    for k,v in binding.items():
        need(type(v) is str and re.fullmatch('[0-9a-f]{'+str(32 if k in ('operationRef','sessionNonce') else 64)+'}',v) is not None,'BINDING_VALUE')
    need(type(root) is str and root.startswith('O:/dsg-shared-runtime-v3/') and root.endswith('/'+binding['operationRef']) and len(root)<=480,'ROOT')
    need(all(re.fullmatch('[A-Za-z0-9_. -]+',p) is not None and p not in ('.','..') and not p.endswith(('.', ' ')) for p in root.removeprefix('O:/dsg-shared-runtime-v3/').split('/')),'ROOT_COMPONENT')
    need(type(deadline_epoch_milliseconds) is int and 0<deadline_epoch_milliseconds<2**53,'DEADLINE')
    need(type(maximum_seconds) is int and 1<=maximum_seconds<=3600,'MAXIMUM')
    need(type(sources) is list and len(sources)==6,'SOURCES')
    bodies=[]
    for row,role in zip(sources,ROLES):
        need(type(row) is dict and set(row)=={'role','raw','sha256'} and row['role']==role,'SOURCE_ROW')
        raw=row['raw'];need(type(raw) is bytes and 0<len(raw)<=1048576,'SOURCE_BOUND')
        need(type(row['sha256']) is str and hashlib.sha256(raw).hexdigest()==row['sha256'],'SOURCE_PIN')
        body=raw.decode('utf-8','strict');need('\x00' not in body and not any(line.lstrip().startswith('#') for line in body.splitlines()),'DEFINITION_SOURCE_ONLY')
        bodies.append(body)
    config=dict(root=root,binding=dict(binding),deadlineEpochMilliseconds=deadline_epoch_milliseconds,maximumSeconds=maximum_seconds)
    text='// Generated no-image API probe; parent admission and locks required.\nvar DSGCalibrationApiProbeOwnedIO={state: "NOT_STARTED",context:{receiptPath:null,phase:"NOT_STARTED"},writeAttempted:false,writeReturned:false,constructorAttempted:false,ownerCreated:false,openAttempted:false,openReturned:false,closeAttempted:false,closeReturned:false,primaryPresent:false,primaryError:null,cleanupPresent:false,cleanupError:null,fileOwner:null,failure:null};\n(function(){try {\n'+'\n;\n'.join(bodies)+'\n'+TAIL.replace('__CONFIG__',json.dumps(config,ensure_ascii=True,separators=(',',':')))+'\n'+DIAGNOSTIC_TAIL.replace('__BINDING__',json.dumps(binding,ensure_ascii=True,separators=(',',':')))
    return text.replace('\r\n','\n').replace('\r','\n').replace('\n','\r\n').encode('utf-8')

FINAL = "native-effects-permit.bin"
GATE = r"""
(function() {
   var cfg=__PERMIT__, timer=new ElapsedTime, last=0, wall=Date.now();
   function check() {
      var now=Date.now(), elapsed=timer.value;
      if (!isFinite(now) || now<wall || !isFinite(elapsed) || elapsed<last ||
          elapsed>=cfg.wait || now>=cfg.deadline || File.exists(cfg.root+'/cancel.json'))
         throw Error('CAL_API_EFFECTS_PERMIT_EXPIRED_OR_CANCELLED');
      wall=now;last=elapsed;
   }
   var path=cfg.root+'/'+cfg.leaf, permit;
   for (;;) {
      check();
      if (File.exists(path)) {
         var attempt=new File;
         try {
            attempt.openForReading(path);
            permit=attempt;
            break;
         } catch(openError) {
            // Close this exact owner once even if opening threw. Any close
            // failure escapes immediately and leaves the probe on hold.
            attempt.close();
         }
      }
      System.msleep(25);
   }
   try {
      check();
      if (permit.size!==32)
         throw Error('CAL_API_EFFECTS_PERMIT_SIZE');
      var raw=permit.read(15,32);
      if (raw.length!==32 || permit.size!==32 ||
          new CryptographicHash(256).hash(raw).toHex()!==cfg.sha256)
         throw Error('CAL_API_EFFECTS_PERMIT_PIN');
   } finally {
      permit.close();
   }
   check();
})();
"""


def need_effects(condition, reason):
    if not condition:
        raise ValueError("API_PROBE_EFFECTS_" + reason)


class EffectsPermit:
    def __init__(self, render, root, scope, publisher):
        self._render = render
        self._publisher = publisher
        self._root = Path(root)
        self._scope = dict(scope)
        self._actor = threading.current_thread()
        self._token = None
        self._pin = None
        self._attempted = False
        self._published = False

    def render(self, sources, scope, root, *, deadline_epoch_milliseconds, maximum_seconds):
        need_effects(threading.current_thread() is self._actor and self._token is None and
             not self._attempted and scope == self._scope and Path(root) == self._root, "RENDER_SCOPE")
        original = self._render(sources, scope, root, deadline_epoch_milliseconds=deadline_epoch_milliseconds,
                                maximum_seconds=maximum_seconds)
        marker = b"(function(){try {\r\n"
        need_effects(original.count(marker) == 1, "EXACT_PROLOGUE")
        token = secrets.token_bytes(32)
        config = json.dumps(dict(root=root, leaf=FINAL, deadline=deadline_epoch_milliseconds,
                                 wait=min(maximum_seconds, 30), sha256=sha256(token).hexdigest()),
                            separators=(",", ":"), ensure_ascii=True)
        guard = GATE.replace("__PERMIT__", config).replace("\n", "\r\n").encode("ascii")
        entry = original.replace(marker, marker + guard, 1)
        self._token = token
        self._pin = dict(path=(self._root / "entry.js").as_posix(), byteLength=len(entry),
                         sha256=sha256(entry).hexdigest())
        return entry

    def grant(self, session, process, custody):
        need_effects(threading.current_thread() is self._actor and not self._attempted, "SINGLE_ATTEMPT")
        self._attempted = True
        token, self._token = self._token, None
        need_effects(token is not None, "MISSING_PREPARED_TOKEN")
        held = session.held
        identity = session.native_identity

        def verify():
            need_effects(session.state == "START_CONSUMED" and session.process is process and
                 session.held is held and held._process is process and session.native_identity == identity and
                 held.identity() == identity and session.preparation["entryPin"] == self._pin and
                 session.preparation["work"] == self._root.as_posix(), "ORIGINAL_PROCESS_OR_ENTRY")
            status = held.observe()
            need_effects(status["identityTrusted"] is True and status["processObservation"] == "HELD_RUNNING",
                 "ORIGINAL_PROCESS_NOT_LIVE")
            session._guard("NATIVE_EFFECTS_PERMIT")
            custody.verify_after_capture(process)
            return True

        self._publisher(self._root, token, verify)
        self._published = True


if __name__=='__main__':raise RuntimeError('DEFINITIONS_ONLY_NO_OPERATIONAL_PARENT')
