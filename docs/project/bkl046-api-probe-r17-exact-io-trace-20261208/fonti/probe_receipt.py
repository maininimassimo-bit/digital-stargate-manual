"""Strict data-only consumer of the no-image native API-probe receipt.

This does not read files, authenticate custody, admit a process, or release one.
The source-bound parent supplies bytes from its qualified stable observation.
Malformed or missing evidence raises; it cannot become a diagnostic ABORT here.
"""
import hashlib,json,re

MAX_BYTES=65536
BINDING_KEYS={'operationRef','sessionNonce','planSha256','implementationSha256'}
LIMITS={'realAstronomicalPixelsRead':False,'sourceIdentityAuthenticated':False,
        'nativeAdmissionGranted':False,'physicalGainQualified':False,
        'readNoiseQualified':False,'qualifiedControls':0,'fullPhysicalVariance':None,
        'significance':None,'scientificValidation':'NOT_VALIDATED'}
PROBE_KEYS={'protocol','state','samplesPerInput','hashCallbacks','forgedViewRejectedBeforeHash',
            'readOnlyTypedArrayGettersUsed'}|set(LIMITS)
RECEIPT_KEYS={'protocol','state','binding','runtime','sha256KnownAnswerPassed',
              'hashCallbacks','probe','error'}|set(LIMITS)

def need(ok,why):
    if not ok:raise ValueError('API_PROBE_RECEIPT_'+why)

def exact(value,wanted):
    return type(value) is type(wanted) and value==wanted

def closed(value,keys,why):
    need(type(value) is dict and set(value)==keys,why)

def limits(value):
    for k,v in LIMITS.items():need(exact(value[k],v),'SCIENTIFIC_LIMIT_'+k)

def binding(value):
    closed(value,BINDING_KEYS,'BINDING')
    for k,v in value.items():
        need(type(v) is str and re.fullmatch('[0-9a-f]{'+str(32 if k in ('operationRef','sessionNonce') else 64)+'}',v) is not None,'BINDING_VALUE')

def pairs(items):
    result={}
    for key,value in items:
        need(key not in result,'DUPLICATE_KEY');result[key]=value
    return result

def no_constant(value):raise ValueError('API_PROBE_RECEIPT_NONFINITE_JSON')

def validate_receipt(raw,expected_binding):
    """Return the exact three-field classification consumed by ApiProbeSession.

    Byte pin identifies only the supplied observation. Matching bindings do not
    grant human, process, UI, filesystem, or coordinator authority.
    """
    need(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,'BYTE_BOUND')
    binding(expected_binding)
    try:
        data=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_constant=no_constant)
    except (UnicodeError,json.JSONDecodeError,RecursionError) as error:
        raise ValueError('API_PROBE_RECEIPT_JSON') from error
    closed(data,RECEIPT_KEYS,'EXACT_KEYS');limits(data)
    need(data['protocol']=='DSG_CALIBRATION_API_PROBE_RESULT_V1','PROTOCOL')
    binding(data['binding']);need(data['binding']==expected_binding,'SCOPE_MISMATCH')
    wanted={'major':1,'minor':9,'release':6,'build':1719}
    closed(data['runtime'],set(wanted),'RUNTIME_KEYS')
    need(all(exact(data['runtime'][k],v) for k,v in wanted.items()),'EXACT_RUNTIME')
    state=data['state'];need(type(state) is str and state in ('PROBE_PASSED','CAPABILITY_UNSUPPORTED','PROBE_ERROR'),'STATE')
    need(type(data['sha256KnownAnswerPassed']) is bool,'KAT_TYPE')
    calls=data['hashCallbacks'];need(type(calls) is int and 1<=calls<=5,'HASH_CALLBACK_BOUND')
    if state=='PROBE_PASSED':
        need(data['sha256KnownAnswerPassed'] is True and calls==5 and data['error'] is None,'PASS_PREREQUISITES')
        probe=data['probe'];closed(probe,PROBE_KEYS,'PROBE_KEYS');limits(probe)
        expected={'protocol':'DSG_CALIBRATION_PAIR_COMPATIBILITY_PROBE_V1',
                  'state':'PASS_SYNTHETIC_API_CONTRACT_ONLY','samplesPerInput':4,'hashCallbacks':4,
                  'forgedViewRejectedBeforeHash':True,'readOnlyTypedArrayGettersUsed':True}
        need(all(exact(probe[k],v) for k,v in expected.items()),'EXACT_PROBE')
    else:
        need(data['probe'] is None,'NEGATIVE_HAS_NO_PROBE')
        error=data['error'];closed(error,{'name','message','stack'},'DIAGNOSTIC_KEYS')
        need(type(error['name']) is str and type(error['message']) is str and (error['stack'] is None or type(error['stack']) is str),'DIAGNOSTIC_TYPES')
        if state=='CAPABILITY_UNSUPPORTED':
            need(data['sha256KnownAnswerPassed'] is True and calls==3,'UNSUPPORTED_HASH_SEQUENCE')
            need(re.fullmatch('CAL_PAIR_ADAPTER_TYPED_ARRAY_INTRINSIC_REQUIRED_(length|byteLength|buffer)',error['message']) is not None,'UNSUPPORTED_DIAGNOSTIC')
        else:
            # A KAT failure happens in the first call. A probe may also fail
            # before its first hash after KAT. Neither becomes probe success.
            need((data['sha256KnownAnswerPassed'] is False and calls==1) or
                 data['sha256KnownAnswerPassed'] is True,'ERROR_HASH_SEQUENCE')
    return {'state':state,'outcome':'SUCCESS' if state=='PROBE_PASSED' else 'ABORT',
            'observationPin':{'sha256':hashlib.sha256(raw).hexdigest(),'byteLength':len(raw)}}

if __name__=='__main__':raise RuntimeError('DEFINITIONS_ONLY_NO_ADMISSION_AUTHORITY')
