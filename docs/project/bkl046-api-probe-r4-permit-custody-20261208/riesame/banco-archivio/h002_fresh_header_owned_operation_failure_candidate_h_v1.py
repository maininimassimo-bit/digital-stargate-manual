"""Explicit primary/cleanup evidence carrier; no formatting of untrusted errors, no cleanup retry."""
def error_record(error):
 if error is None:return None
 record={'type':'UNKNOWN','stringificationSkipped':True}
 try:record['type']=type(error).__name__
 except BaseException:pass
 for key in ('stage','winerror','errno'):
  try:value=getattr(error,key,None)
  except BaseException:record[key+'Unavailable']=True;continue
  if value is None or type(value) in (str,int,bool):record[key]=value[:256] if type(value) is str else value
 return record
class OwnedOperationFailure(RuntimeError):
 def __init__(self,label,primary,cleanup,context,owner=None):
  RuntimeError.__init__(self,label);self.stage=label
  self.primary_error=primary;self.cleanup_error=cleanup;self.resource_context=context;self.resource_owner=owner
 def details(self):
  return {'stage':self.stage,'primary':error_record(self.primary_error),'cleanup':error_record(self.cleanup_error),'resourceContext':self.resource_context,'automaticRetryAuthorized':False}
