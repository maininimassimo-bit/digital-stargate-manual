"""Offline sequencing adapter. No live R4 provider, service or CLI is installed."""
from tools.scientific_transients.campaign_triplet import CampaignTriplet,require,ProtocolError,read_json,write_new,fingerprint
from uuid import UUID
from tools.scientific_transients.campaign_evidence import release_guard
class Recorded:
    def __init__(self,transport):
        self.transport=transport
        self.closure=None
    def request(self,path,value=None):
        if not path.endswith('/frame-closures'):
            return self.transport.request(path,value)
        require(self.closure is None,'ACK_DUPLICATE')
        body=fingerprint(value)
        answer=self.transport.request(path,value)
        self.closure=(body,fingerprint(answer))
        return answer
    def post(self,path,value):
        return self.transport.post(path,value)

class Observed:
    def __init__(self,lease,key,rid,process):
        self.lease,self.key,self.rid,self.process=lease,key,rid,process
        self.pid=process.pid
        self.used=False
    def close_after_retained_terminal(self):
        require(not self.used,'CLOSE_ONCE')
        self.used=True
        code=self.process.close_after_retained_terminal()
        require(type(code) is int and code==0 and self.lease.verify_exit_before_report(
            self.key,self.rid,self.process,self.pid) is True,'EXIT_UNCONFIRMED')
        return code

class Sequential(CampaignTriplet):
    def _release_evidence(self):
        return dict(self._custody_pins)

    def _custody_evidence(self):
        for path, pin in self._custody_pins.items():
            require(read_json(path)[1] == pin, 'CUSTODY_RECORD_CHANGED')

    def _custody_write(self, path, value):
        self._custody_pins[path] = write_new(path, value)

    def _entry_evidence(self):
        self._custody_evidence()

    def _review_binding(self, ordinal):
        return {}

    def run(self,*a,**kw):
        raise ProtocolError('OWNER_PATH_EXCLUDED')
    def run_worker(self,handoff,worker_transport,*,custodian=None,native_launch_authorized=False,clock=None,sleep=None):
        require(custodian is not None and clock is not None and sleep is not None,'BOUND_PROVIDER_REQUIRED')
        require(not hasattr(self,'_provider'),'ONCE')
        self._provider=custodian
        self._seen=set()
        self._next=0
        self._release_pins=[]
        self._custody_pins={}
        self._live=None
        return super().run_worker(handoff,worker_transport,native_launch_authorized=native_launch_authorized,
                                  spawn=self._spawn,clock=clock,sleep=sleep)
    def _execute_frame(self,ordinal,plan,frame_dir,worker_transport,intent_sha,spawn,clock,sleep):
        require(ordinal==self._next and self._live is None and spawn==self._spawn,'FRAME_ORDER')
        binding=dict(selection=self.selection_sha,intent=intent_sha,ordinal=ordinal,plan=plan.sha,
                     operation=plan.value['operationRef'],job=plan.value['jobId'],manifest=plan.value['manifestSha256'])
        binding.update(self._review_binding(ordinal))
        self._custody_write(frame_dir/'custody-intent.json',binding)
        key=fingerprint(binding)
        self._entry_evidence()
        lease=self._provider.acquire(dict(binding))
        rid=lease.reservation
        require(lease.operation==binding['operation'] and UUID(rid).int and str(UUID(rid))==rid and rid not in self._seen and lease.binding==key and lease.admitted is True,'LEASE')
        self._seen.add(rid)
        self._live=(ordinal,lease,key,rid,plan.roots['run'])
        self._consumed=False
        self._observed=False
        self._custody_write(frame_dir/'custody-acquired.json',dict(reservation=rid,binding=key))
        self._custody_evidence()
        channel=Recorded(worker_transport)
        super()._execute_frame(ordinal,plan,frame_dir,channel,intent_sha,spawn,clock,sleep)
        require(self._observed,'EXIT_MISSING')
        ack,ack_sha=read_json(frame_dir/'closure-ack.json')
        intent,intent_pin=read_json(frame_dir/'closure-intent.json')
        require(channel.closure==(intent_pin,ack_sha) and intent['nativeStopEvidenceSha256']==self._stop and
                read_json(frame_dir.parent/(str(ordinal)+'-stop-evidence.json'))[1]==self._stop,'ACK_CHANGED')
        require(ack['admissionSha256']==self._admission and ack['status']=='COMPLETED','ACK')
        self._custody_pins.update({
            frame_dir/'closure-intent.json':intent_pin,
            frame_dir/'closure-ack.json':ack_sha,
            frame_dir.parent/(str(ordinal)+'-stop-evidence.json'):self._stop,
        })
        self._custody_write(frame_dir/'custody-release-intent.json',dict(reservation=rid,binding=key,ack=ack_sha))
        with release_guard(self.directory, self._release_evidence()) as verify:
            require(lease.operation==binding['operation'] and lease.binding==key and lease.reservation==rid and lease.admitted is True and
                    lease.verify_ack(key,rid,intent_pin,ack_sha,ack['closureSha256']) is True,'ACK_BINDING')
            require(lease.operation==binding['operation'] and lease.binding==key and lease.reservation==rid and lease.admitted is True,'STALE_RELEASE')
            self._custody_evidence()
            verify()
            receipt=lease.release_after_ack(key,rid,ack_sha)
            require(receipt==dict(binding=key,reservation=rid,ack=ack_sha,status='RELEASED'),'RELEASE')
            release_path=frame_dir/'custody-release.json'
            self._custody_write(release_path,receipt)
            self._release_pins.append(self._custody_pins[release_path])
            self._custody_evidence()
        self._live=None
        self._next+=1
    def verify(self):
        super().verify()
        if hasattr(self, '_custody_pins'):
            self._custody_evidence()
    def _complete(self,intent_sha):
        require(self._live is None and len(self._release_pins)==self._next==3,'RELEASES_REQUIRED')
        return super()._complete(intent_sha)
    def _spawn(self,directory):
        ordinal,lease,key,rid,expected=self._live
        require(not self._consumed and directory==expected and lease.admitted is True and
                lease.operation==self.plans[ordinal].value['operationRef'] and lease.binding==key and lease.reservation==rid,'STALE_LEASE')
        self._entry_evidence()
        self._consumed=True
        self._process=lease.spawn_once(key,rid,directory)
        return Observed(lease,key,rid,self._process)
    def _stop_evidence(self,ordinal,plan,adapter,outcome):
        result=super()._stop_evidence(ordinal,plan,adapter,outcome)
        i,lease,key,rid,_=self._live
        require(i==ordinal and self._consumed and not self._observed and
                lease.verify_original_exit(key,rid,self._process,result[2]) is True,'ORIGINAL_EXIT')
        self._stop=result[2]
        self._admission=result[0]['admissionSha256']
        self._observed=True
        return result
