"""Real loopback HTTP with synthetic identities/data; no cloud, native run or scientific acceptance."""
import copy
import hashlib
import threading
import unittest
import urllib.request
import urllib.error
from http.server import HTTPServer

from tools.pixinsight.local_pilot.broker import Broker, encode, decode, ProtocolError
from tools.pixinsight.local_pilot.transport_http import handler_for, AuthError
from tools.scientific_transients.queue import TransientQueue, CAMPAIGN_PROFILE
from tools.scientific_transients import test_confirmatory_campaign as fixtures
ref,sha=fixtures.ref,fixtures.sha

TOKEN='b'*64
LEGACY_TOKEN='c'*64
BASE='/v1/transient-analysis/campaigns'
WORKER='/v1/transient-analysis/worker/campaigns'


class CampaignHttpTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.CampaignTests();self.fixture.setUp();f=self.fixture
        self.queue=TransientQueue(f.store,ref(2),lambda:f.now,state_ref=ref(93),capacity_profile=CAMPAIGN_PROFILE)
        f.service.job_reader=self.queue.status
        def owner(token):
            if token!='synthetic-owner':raise AuthError()
        self.owner=owner
        self.server=HTTPServer(('127.0.0.1',0),self.handler())
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.addCleanup(self.close)

    def handler(self,enabled=True):
        return handler_for(Broker(self.fixture.store,ref(90)),self.owner,'https://portal.invalid',
               hashlib.sha256(LEGACY_TOKEN.encode()).hexdigest(),transient=self.queue,
               transient_worker_digest=hashlib.sha256(TOKEN.encode()).hexdigest(),
               campaigns=self.fixture.service if enabled else None)

    def close(self):
        self.server.shutdown();self.server.server_close();self.thread.join()

    def request(self,path,body=None,token=None,owner=False):
        headers={'Content-Type':'application/json'}
        if token:headers['Authorization']='Bearer '+token
        if owner:headers['Origin']='https://portal.invalid'
        request=urllib.request.Request('http://127.0.0.1:'+str(self.server.server_port)+path,
                    None if body is None else encode(body),headers)
        try:
            with urllib.request.urlopen(request,timeout=5) as response:return response.status,decode(response.read())
        except urllib.error.HTTPError as error:
            with error:return error.code,decode(error.read())

    def preflight_body(self):
        f = self.fixture
        return dict(algorithmSha256=sha(20), contractSha256=sha(30),
                    inputWitnessRefs=[r['witnessRef'] for r in f.inputs],
                    witnessSha256s=[fixtures.fingerprint(r) for r in f.inputs])

    def test_reserved_batch_transport(self):
        from tools.scientific_transients.sample_request import build_request
        f = self.fixture
        batch = copy.deepcopy(f.inputs)
        for i, row in enumerate(batch):
            row['witnessRef'] = ref(30000+i)
            row['correlationRef'] = ref(40000+i)
            for j, frame in enumerate(row['frames']):
                n = 50000+3*i+j
                frame.update(frameRef=ref(n), exposureRef=ref(n+1000), sha256=sha(n))
        self.assertTrue(16384 < len(encode(batch)) < 131072)
        key = f.service.key
        before = f.store.get(key)
        state_pin = decode(before[0])['stateSha256']
        import os
        import runpy
        from pathlib import Path
        from unittest.mock import patch
        app = Path(__file__).resolve().parents[2] / 'infrastructure/pixinsight-pilot/app.py'
        configure = runpy.run_path(str(app))['reserved_batch_binding']
        token_batch = 'e'*64
        credential = hashlib.sha256(token_batch.encode()).hexdigest()
        prefix = 'DSG_S1_BATCH_'
        cfg = {prefix+'MODE': 'OWNER_AUTHORIZED_SINGLE_BATCH', prefix+'OWNER_REF': ref(3),
               prefix+'STATE_REF': ref(1), prefix+'STATE_SHA256': state_pin,
               prefix+'REQUESTS_SHA256': fixtures.fingerprint(batch), prefix+'WORKER_SHA256': credential}
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(configure(f.store, self.queue))
        for bad in [{k:v for k,v in cfg.items() if k != omit} for omit in cfg] + [
                {**cfg, 'DSG_S1_PREFLIGHT_MODE':'OWNER_READ_ONLY'}, {**cfg, prefix+'OWNER_REF':ref(2)},
                {**cfg, prefix+'MODE':'WRITE'}, {**cfg, prefix+'WORKER_SHA256':state_pin}]:
            with patch.dict(os.environ, bad, clear=True), self.assertRaises(ProtocolError):
                configure(f.store, self.queue)
        with patch.dict(os.environ, cfg, clear=True):
            binding = configure(f.store, self.queue)
            with self.assertRaises(ProtocolError):
                configure(f.store, None)
        binding[0].clock = lambda:f.now
        def bind(value, **kwargs):
            return handler_for(Broker(f.store, ref(90)), self.owner, 'https://portal.invalid',
                    hashlib.sha256(LEGACY_TOKEN.encode()).hexdigest(), transient=self.queue,
                    transient_worker_digest=hashlib.sha256(TOKEN.encode()).hexdigest(),
                    reserved_batch=value, **kwargs)
        path = WORKER + '/reserved-batch'
        self.assertEqual(self.request(path, {}, TOKEN)[0], 404)
        for kw in [dict(campaigns=f.service), dict(sample_reader=lambda _: {})]:
            with self.assertRaises(ProtocolError):
                bind(binding, **kw)
        with self.assertRaises(ProtocolError):
            bind((f.service, state_pin, 'invalid'))
        for other in (LEGACY_TOKEN, TOKEN):
            with self.assertRaisesRegex(ProtocolError, 'S1_BATCH_DISTINCT_CREDENTIAL'):
                bind((*binding[:3], hashlib.sha256(other.encode()).hexdigest()))
        self.server.RequestHandlerClass = bind(binding)
        for token, origin in [('synthetic-owner', True), (token_batch, True), (TOKEN, False), (LEGACY_TOKEN, False),
                              ('d'*64, False), (None, False)]:
            self.assertEqual(self.request(path, {}, token, origin)[0], 403)
        self.assertEqual(self.request(path, token=token_batch)[0], 404)
        self.assertEqual(self.request(path, 'x'*131072, token_batch)[0], 400)
        self.assertEqual(self.request('/v1/transient-analysis/worker/claim', {}, token_batch)[0], 403)
        self.assertEqual(self.request(WORKER+'/inputs', {}, token_batch)[0], 403)
        for suffix in ['/inputs', '/'+ref(10)+'/executions']:
            self.assertEqual(self.request(WORKER+suffix, {}, TOKEN)[0], 404)
        for suffix in ['', '/sample-preflight', '/inputs/'+ref(100)+'/review', '/'+ref(10)+'/freeze']:
            self.assertEqual(self.request(BASE+suffix, {}, 'synthetic-owner', True)[0], 404)
        self.assertEqual(self.request(path, dict(requests=batch), token_batch)[0], 400)
        self.assertEqual(self.request(path, batch[::-1], token_batch)[0], 400)
        self.assertEqual(f.store.get(key), before)
        status, records = self.request(path, batch, token_batch)
        self.assertEqual(status, 200)
        payload = build_request(records, ordered_refs=[r['witnessRef'] for r in batch],
                                algorithm_sha256=sha(20), contract_sha256=sha(30))
        self.assertEqual(f.service.sample_preflight(payload)['blockers'], ['OWNER_INPUT_REVIEW_MISSING'])
        after = f.store.get(key)
        self.assertEqual(self.request(path, batch, token_batch)[0], 400)
        self.assertEqual(f.store.get(key), after)
        self.assertEqual(decode(before[0])['plans'], decode(after[0])['plans'])
        self.assertEqual(f.jobs, {})

    def test_pilot_read_only_binding(self):
        import os
        import runpy
        from pathlib import Path
        from unittest.mock import patch
        app = Path(__file__).resolve().parents[2] / 'infrastructure/pixinsight-pilot/app.py'
        bind = runpy.run_path(str(app))['sample_reader']
        f = self.fixture
        before = f.store.get(f.service.key)
        prefix = 'DSG_S1_PREFLIGHT_'
        cfg = {prefix+'MODE': 'OWNER_READ_ONLY', prefix+'OWNER_REF': ref(3),
               prefix+'STATE_REF': ref(1), prefix+'STATE_SHA256': decode(before[0])['stateSha256']}
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(bind(f.store, self.queue))
        for change in ({prefix+'MODE': 'WRITE'}, {prefix+'OWNER_REF': ref(2)},
                       {prefix+'OTHER': '1'}, {prefix+'STATE_SHA256': 'x'}):
            with patch.dict(os.environ, {**cfg, **change}, clear=True), self.assertRaises(ProtocolError):
                bind(f.store, self.queue)
        with patch.dict(os.environ, cfg, clear=True):
            for store, queue in [(object(), self.queue), (f.store, None),
                                 (f.store, TransientQueue(f.store, ref(2)))]:
                with self.assertRaises(ProtocolError):
                    bind(store, queue)
            reader = bind(f.store, self.queue)
        def handler(campaigns=None):
            return handler_for(Broker(f.store, ref(90)), self.owner, 'https://portal.invalid',
                               hashlib.sha256(LEGACY_TOKEN.encode()).hexdigest(), transient=self.queue,
                               transient_worker_digest=hashlib.sha256(TOKEN.encode()).hexdigest(),
                               campaigns=campaigns, sample_reader=reader)
        with self.assertRaises(ProtocolError):
            handler(f.service)
        self.server.RequestHandlerClass = handler()
        path = BASE + '/sample-preflight'
        body = self.preflight_body()
        self.assertEqual(self.request(path, body, TOKEN, True)[0], 403)
        self.assertEqual(self.request(path, body, 'synthetic-owner')[0], 403)
        self.assertEqual(self.request(WORKER+'/inputs', {}, TOKEN)[0], 404)
        self.assertEqual(self.request(BASE, {}, 'synthetic-owner', True)[0], 404)
        self.assertEqual(self.request(path, token='synthetic-owner', owner=True)[0], 404)
        self.assertEqual(self.request(path, body, 'synthetic-owner', True)[0], 200)
        self.assertEqual(f.store.get(f.service.key), before)
        f.review(0)
        with self.assertRaisesRegex(ProtocolError, 'S1_PREFLIGHT_STATE_CHANGED'):
            reader(dict(body, witnessSha256s=[sha(99)]*59))
        self.assertEqual(self.request(path, body, 'synthetic-owner', True)[0], 400)

    def test_preflight_is_owner_only_read_only_and_pinned(self):
        f = self.fixture
        path = BASE + '/sample-preflight'
        body = self.preflight_body()
        before = f.store.get(f.service.key)
        for token in (None, TOKEN, LEGACY_TOKEN, 'wrong'):
            self.assertEqual(self.request(path, body, token, True)[0], 403)
        self.assertEqual(self.request(path, body, 'synthetic-owner', False)[0], 403)
        self.assertEqual(self.request(path, token='synthetic-owner', owner=True)[0], 404)
        for change in (dict(witnessSha256s=body['witnessSha256s'][::-1]),
                       dict(inputWitnessRefs=body['inputWitnessRefs'][:-1]),
                       dict(inputWitnessRefs=[ref(100)] * 59), dict(approve=True),
                       dict(algorithmSha256=True), dict(witnessSha256s=None)):
            self.assertEqual(self.request(path, dict(body, **change), 'synthetic-owner', True)[0], 400)
        status, result = self.request(path, body, 'synthetic-owner', True)
        self.assertEqual(status, 200)
        self.assertEqual(result['blockers'], ['OWNER_INPUT_REVIEW_MISSING'])
        self.assertEqual(result['registryStateSha256'], decode(before[0])['stateSha256'])
        self.assertEqual(result['selectionSha256'], fixtures.fingerprint(body))
        self.assertEqual(result['inputReviewSha256'], f.plan['inputReviewSnapshotSha256'])
        self.assertFalse(result['freezeAuthorized'] or result['executionAuthorized'])
        self.assertEqual(f.store.get(f.service.key), before)

    def test_preflight_missing_state_and_no_plan(self):
        f = self.fixture
        service = fixtures.ConfirmatoryCampaigns(f.store, ref(999), ref(2), ref(3),
                                                 f.service.job_reader, lambda: f.now)
        body = self.preflight_body()
        with self.assertRaisesRegex(ProtocolError, 'PREFLIGHT_STATE_MISSING'):
            service.sample_preflight(body)
        self.assertIsNone(f.store.get(service.key)[0])
        for item in f.inputs:
            service.register_inputs(item)
        before = f.store.get(service.key)
        self.assertEqual(service.sample_preflight(body)['blockers'], ['OWNER_INPUT_REVIEW_MISSING'])
        self.assertEqual(service.view(), {'campaigns': []})
        self.assertEqual(f.store.get(service.key), before)

    def test_preflight_frozen_and_reencoded_inputs(self):
        f = self.fixture
        body = self.preflight_body()
        f.freeze()
        for i, purpose in enumerate(('SYNTHETIC', 'DEVELOPMENT')):
            w = copy.deepcopy(f.inputs[i])
            w.update(purpose=purpose, witnessRef=ref(900+i))
            for frame in w['frames']:
                frame['sha256'] = sha(99999)
                frame['frameRef'] = ref(99999)
            f.service.register_inputs(w)
        before = f.store.get(f.service.key)
        result = f.service.sample_preflight(body)
        self.assertEqual(result['blockers'], ['DEVELOPMENT_INPUT_OVERLAP', 'EARLIER_FROZEN_SAMPLE_REUSED'])
        self.assertEqual(f.store.get(f.service.key), before)
        self.assertNotIn('DEVELOPMENT_INPUT_OVERLAP', f.service.view(ref(10))['blockers'])

    def test_owner_worker_and_legacy_credentials_cannot_cross_campaign_roles(self):
        for token,origin in [(None,False),(TOKEN,False),('not-owner',True),(LEGACY_TOKEN,False)]:
            self.assertEqual(self.request(BASE,token=token,owner=origin)[0],403)
        code,_=self.request(BASE,token='synthetic-owner',owner=True);self.assertEqual(code,200)
        self.assertEqual(self.request(WORKER+'/inputs',self.fixture.inputs[0],'synthetic-owner',True)[0],403)
        self.assertEqual(self.request(BASE,self.fixture.request,TOKEN)[0],403)
        self.assertEqual(self.request(WORKER+'/'+ref(10)+'/freeze',{},TOKEN)[0],404)
        self.assertEqual(self.request(BASE+'/inputs/'+ref(100)+'/review',{},TOKEN)[0],403)

    def test_input_registration_read_and_owner_review_need_separate_roles(self):
        f=self.fixture;r=copy.deepcopy(f.inputs[0]);r['witnessRef']=ref(40000)
        code,row=self.request(WORKER+'/inputs',r,TOKEN);self.assertEqual(code,200)
        self.assertNotIn('review',row);self.assertEqual(row['evidenceOrigin'],'AUTHENTICATED_WORKER_REPORTED_NOT_ATTESTED')
        code,view=self.request(BASE+'/inputs/'+ref(40000),token='synthetic-owner',owner=True)
        self.assertEqual(code,200);self.assertEqual(view['sha256'],row['sha256'])
        f.review(0);review=f.service.input_view(ref(100))['review']['request']
        review=copy.deepcopy(review);review['witnessSha256']=row['sha256'];review['decisionId']=ref(40001)
        code,result=self.request(BASE+'/inputs/'+ref(40000)+'/review',review,'synthetic-owner',True)
        self.assertEqual(code,200);self.assertEqual(result['actorRef'],ref(3))
        self.assertNotIn('review',self.request(WORKER+'/inputs',r,TOKEN)[1])
        self.assertEqual(self.request(BASE+'/inputs/'+ref(40000)+'/review',review,TOKEN)[0],403)

    def test_server_side_job_binding_and_outcome_review_over_http(self):
        f=self.fixture;f.freeze();r=f.execution(0)
        for j,item in enumerate(r['jobs']):
            binding={'bindingRef':ref(16000+j),'inputRef':item['frameRef'],'referenceRef':ref(50000),
                     'algorithmRef':ref(20),'contractRef':ref(30)}
            self.queue.register(binding);self.queue.create({'requestId':item['jobId'][4:],'bindingRef':binding['bindingRef']})
            job=self.queue.claim({'workerId':ref(2),'rootId':ref(92)})['job'];item['attemptId']=job['attemptId']
            update={'attemptId':job['attemptId'],'leaseToken':job['leaseToken'],'sequence':1,'stage':'RUNNING','result':None}
            self.queue.report(job['jobId'],update)
            update.update(sequence=2,stage='COMPLETED',result={'reportSha256':item['reportSha256'],
                          'bindingRef':binding['bindingRef'],'qualityCounts':{'measured':1,'excluded':0,'incomplete':0}})
            self.queue.report(job['jobId'],update)
        code,record=self.request(WORKER+'/'+ref(10)+'/executions',r,TOKEN)
        self.assertEqual(code,200);self.assertTrue(record['technicalCompleted'])
        self.assertEqual(self.request(WORKER+'/'+ref(10)+'/executions',r,'synthetic-owner',True)[0],403)
        review={'decisionId':ref(40002),'executionSha256':record['sha256'],'acceptRecordedOutcome':True}
        self.assertEqual(self.request(BASE+'/'+ref(10)+'/review-outcome',review,TOKEN)[0],403)
        self.assertEqual(self.request(BASE+'/'+ref(10)+'/review-outcome',review,'synthetic-owner',True)[0],200)
        code,view=self.request(BASE+'/'+ref(10),token='synthetic-owner',owner=True)
        self.assertEqual(code,200);self.assertEqual(view['qualifiedControls'],1)
        self.assertNotIn('review',self.request(WORKER+'/'+ref(10)+'/executions',r,TOKEN)[1])
        self.assertIsNone(view['statisticalResult']);self.assertEqual(view['status'],'BLOCKED')
        self.assertNotIn('leaseToken',str(view));self.assertEqual(len(self.queue.status()['jobs']),3)

    def test_disabled_composition_keeps_authenticated_404(self):
        self.server.RequestHandlerClass=self.handler(enabled=False)
        self.assertEqual(self.request(BASE,token='synthetic-owner',owner=True)[0],404)
        self.assertEqual(self.request(BASE,token='not-owner',owner=True)[0],403)

    def test_forged_authority_field_and_malformed_payload_are_not_authenticated_reviews(self):
        r=copy.deepcopy(self.fixture.inputs[0]);r['authority']='AUTHENTICATED_OWNER_SCIENTIFIC_DECISION'
        self.assertEqual(self.request(WORKER+'/inputs',r,TOKEN)[0],400)
        r=copy.deepcopy(self.fixture.inputs[0]);r['frames'][0]['role']=[]
        self.assertEqual(self.request(WORKER+'/inputs',r,TOKEN)[0],400)
        self.assertEqual(self.fixture.service.view(ref(10))['qualifiedControls'],0)

    def test_campaign_worker_configuration_must_match_transient_queue(self):
        self.fixture.service.worker_id=ref(999)
        with self.assertRaisesRegex(ProtocolError,'WORKER_BINDING'):self.handler()


if __name__=='__main__':unittest.main()
