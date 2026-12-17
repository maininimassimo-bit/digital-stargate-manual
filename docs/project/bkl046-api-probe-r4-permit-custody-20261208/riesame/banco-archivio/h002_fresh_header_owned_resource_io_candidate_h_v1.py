"""Explicit own-resource operation/cleanup carrier; never retry after uncertain effects.
Raw binary file I/O avoids BufferedWriter close retrying buffered writes after failure.
No process, shared-state or native action. A reviewed caller must retain raised carriers.
"""
import os
from pathlib import Path
from h002_fresh_header_owned_operation_failure_candidate_h_v1 import OwnedOperationFailure
class OwnedIOFailure(OwnedOperationFailure):
 def details(self):
  result=super().details();current=self.primary_error;chain=[];seen={id(self)}
  while isinstance(current,OwnedOperationFailure) and id(current) not in seen and len(chain)<16:
   seen.add(id(current));chain.append(OwnedOperationFailure.details(current));current=current.primary_error
  result['nestedPrimaryOwnedFailures']=chain;result['nestedPrimaryDiagnosticTruncated']=isinstance(current,OwnedOperationFailure)
  return result

def run_owned_resource(opener,action,label,context,owner=None):
 context=dict(context,openAttempted=True,acquisitionOutcome='RAISED_UNKNOWN',resourceReturned=False,closeAttempted=False,closeOutcome='NOT_ACQUIRED',automaticRetryAuthorized=False)
 resource=None;primary=None;cleanup=None;result=None
 retained={'callerOwner':owner,'resource':None,'opener':opener,'action':action}
 try:resource=opener()
 except BaseException as error:
  raise OwnedIOFailure(label+'_OPEN_FAILED',error,None,context,retained) from error
 retained['resource']=resource;context['resourceReturned']=True;context['acquisitionOutcome']='OWN_RESOURCE_RETURNED'
 try:result=action(resource)
 except BaseException as error:primary=error
 finally:
  # Consume the one explicit cleanup attempt before calling potentially failing code.
  context['closeAttempted']=True;context['closeOutcome']='RAISED_UNKNOWN'
  try:resource.close();context['closeOutcome']='CLOSE_RETURNED_WITHOUT_EXCEPTION'
  except BaseException as error:cleanup=error
 if primary is not None or cleanup is not None:
  # A nested carrier already represents the failed resource exactly. Successful
  # outer cleanup must not replace its identity with another reporting wrapper.
  if isinstance(primary,OwnedOperationFailure) and cleanup is None:raise primary
  raise OwnedIOFailure(label+'_OR_OWN_CLOSE_FAILED',primary,cleanup,context,retained) from (primary if primary is not None else cleanup)
 return result

def write_exclusive(path,data,owner=None):
 if type(data) is not bytes:raise TypeError('OWN_RAW_WRITE_BYTES_REQUIRED')
 p=Path(path);context={'path':str(p),'mode':'xb','buffering':0,'requestedBytes':len(data),'returnedWriteBytes':None,'flushAttempted':False,'fsyncAttempted':False}
 def action(stream):
  # Context dictionary is also held by the closure in a failure's owner record.
  count=stream.write(data);context['returnedWriteBytes']=count if type(count) is int else None
  if type(count) is not int or count!=len(data):raise RuntimeError('OWN_RAW_SHORT_WRITE_NO_RETRY')
  context['flushAttempted']=True;stream.flush();context['fsyncAttempted']=True;os.fsync(stream.fileno())
 try:return run_owned_resource(lambda:p.open('xb',buffering=0),action,'OWN_EXCLUSIVE_RAW_WRITE',context,owner)
 except OwnedIOFailure as error:
  # Copy action progress into the explicit context without formatting any errors.
  error.resource_context.update(context);raise

def read_once(path,limit,owner=None):
 if type(limit) is not int or limit<0:raise ValueError('OWN_READ_LIMIT_REQUIRED')
 p=Path(path)
 return run_owned_resource(lambda:p.open('rb',buffering=0),lambda stream:stream.read(limit),'OWN_BOUNDED_RAW_READ',{'path':str(p),'mode':'rb','buffering':0,'requestedBytes':limit},owner)

def directory_names_once(path,limit=4096,owner=None):
 p=Path(path)
 def action(iterator):
  names=[]
  for item in iterator:
   names.append(item.name)
   if len(names)>limit:raise ValueError('OWN_DIRECTORY_ENTRY_BUDGET_EXHAUSTED')
  return names
 return run_owned_resource(lambda:os.scandir(p),action,'OWN_DIRECTORY_ENUMERATION',{'path':str(p),'entryLimit':limit},owner)
