"""Decode an explicit native exception marker; absent receipts never imply abort.

The production provider must additionally verify actual CUA terminal evidence,
same original live process/entry/window, fresh idle empty UI and scoped custody.
This decoder grants no process, file, admission or release authority.
"""
import hashlib,json
from tools.scientific_transients import probe_receipt

FIELDS={'protocol','binding','error','realAstronomicalPixelsRead','scientificValidation','qualifiedControls','ownedIO'}
PREFIX='DSG_CAL_API_PROBE_DIAGNOSTIC_ABORT '
def need(ok,why):
    if not ok:raise ValueError('API_PROBE_NATIVE_DIAGNOSTIC_'+why)
def decode(raw,scope):
    need(type(raw) is bytes and 0<len(raw)<=65536,'BOUNDED_BYTES')
    probe_receipt.binding(scope)
    value=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=probe_receipt.pairs,parse_constant=probe_receipt.no_constant)
    need(type(value) is dict and set(value)==FIELDS and value['protocol']=='DSG_CAL_API_NATIVE_DIAGNOSTIC_V2','EXACT_FIELDS')
    probe_receipt.binding(value['binding']);need(value['binding']==scope,'SAME_SCOPE')
    error=value['error'];need(type(error) is dict and set(error)=={'name','message','stack'},'ERROR_FIELDS')
    need(type(error['name']) is str and type(error['message']) is str and (error['stack'] is None or type(error['stack']) is str),'ERROR_TYPES')
    need(value['realAstronomicalPixelsRead'] is False and value['scientificValidation']=='NOT_VALIDATED' and type(value['qualifiedControls']) is int and value['qualifiedControls']==0,'SCIENTIFIC_LIMITS')
    io=value['ownedIO']
    need(type(io) is dict and set(io)=={'state','context','flags','primaryPresent','primary','cleanupPresent','cleanup'},'IO_FIELDS')
    need(io['state'] in ('NOT_STARTED','COMPLETED','UNCERTAIN'),'IO_STATE')
    context=io['context'];need(type(context) is dict and set(context)=={'receiptPath','phase'},'IO_CONTEXT')
    need(type(context['phase']) is str and context['phase'] in ('NOT_STARTED','WRITE','CONSTRUCT','OPEN','READBACK'),'IO_PHASE')
    need(context['receiptPath'] is None or (type(context['receiptPath']) is str and len(context['receiptPath'])<=512 and context['receiptPath'].startswith('O:/dsg-shared-runtime-v3/') and context['receiptPath'].endswith('/'+scope['operationRef']+'/probe-receipt.json')),'IO_PATH')
    flags=io['flags'];need(type(flags) is dict and set(flags)=={'writeAttempted','writeReturned','constructorAttempted','ownerCreated','openAttempted','openReturned','closeAttempted','closeReturned'} and all(type(v) is bool for v in flags.values()),'IO_FLAGS')
    for prefix,previous in (('write','writeAttempted'),('open','openAttempted'),('close','closeAttempted')):
        need(not flags[prefix+'Returned'] or flags[previous],'IO_RETURN_WITHOUT_ATTEMPT')
    need(not flags['constructorAttempted'] or flags['writeReturned'],'IO_CONSTRUCTOR_ORDER')
    need(not flags['ownerCreated'] or flags['constructorAttempted'],'IO_OWNER_ORDER')
    need(not flags['openAttempted'] or flags['ownerCreated'],'IO_OPEN_ORDER')
    need(not flags['closeAttempted'] or flags['openAttempted'],'IO_CLOSE_ORDER')
    for label in ('primary','cleanup'):
        need(type(io[label+'Present']) is bool,'IO_ERROR_PRESENCE')
        rec=io[label]
        if io[label+'Present']:
            need(type(rec) is dict and set(rec)=={'name','message','stack'} and type(rec['name']) is str and type(rec['message']) is str and (rec['stack'] is None or type(rec['stack']) is str),'IO_ERROR_RECORD')
        else:need(rec is None,'IO_ABSENT_ERROR')
    if io['state']=='NOT_STARTED':
        need(not any(flags.values()) and not io['primaryPresent'] and not io['cleanupPresent'] and context=={'receiptPath':None,'phase':'NOT_STARTED'},'IO_NOT_STARTED')
    if io['state']=='COMPLETED':
        need(all(flags.values()) and not io['cleanupPresent'] and context['receiptPath'] is not None and context['phase']=='READBACK','IO_COMPLETE_PROOF')
    return value
def classify(raw,scope):
    value=decode(raw,scope)
    need(value['ownedIO']['state']!='UNCERTAIN','OWNED_IO_UNCERTAIN_HOLD')
    return dict(state='NATIVE_DIAGNOSTIC_ABORT',outcome='ABORT',observationPin=dict(sha256=hashlib.sha256(raw).hexdigest(),byteLength=len(raw)))

if __name__=='__main__':raise RuntimeError('DEFINITIONS_ONLY_ACTUAL_TERMINAL_CUSTODY_REQUIRED')
