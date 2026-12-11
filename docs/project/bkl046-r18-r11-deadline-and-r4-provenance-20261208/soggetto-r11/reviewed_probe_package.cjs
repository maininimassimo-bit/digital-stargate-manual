'use strict';
// Adapt the existing R6 operator's authenticated-buffer then VM-loader pattern
// for this package. No child/process/UI/common-state operation is exposed here.
const vm=require('node:vm');
const WORK='O:/dsg-shared-runtime-v3/';
const COMMON='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/';
const EXTERNAL=new Set(['coordinator.py','original-parent-adapter.cjs','MANIFEST-R4.json','ARB-R4.md','RQ-R4.md','CURRENT.json'].map(n=>COMMON+n));
const MODULE_NAMES={root:'probe_root_operator_r3.cjs',publication:'probe_ui_publication_r2.cjs',common:'probe_common_owner_r3.cjs',channel:'probe_parent_channel_r2.cjs',parser:'probe_passive_parser.cjs',storage:'probe_storage_custody.cjs'};
function need(ok,why){if(!ok)throw Error('API_PROBE_PACKAGE_'+why);}
function validPin(row){need(row&&Object.keys(row).sort().join(',')==='byteLength,path,sha256'&&typeof row.path==='string'&&(row.path.startsWith(WORK)||EXTERNAL.has(row.path))&&!row.path.includes('..')&&Number.isSafeInteger(row.byteLength)&&row.byteLength>=0&&row.byteLength<=134217728&&typeof row.sha256==='string'&&/^[a-f0-9]{64}$/.test(row.sha256),'EXACT_K_PIN');}
function makeFrozenProbePackage(verifyReviews,coordinator){
 if(typeof verifyReviews!=='function')throw new Error('API_PROBE_PACKAGE_PROTECTED_REVIEW_VERIFIER_REQUIRED');
 return class FrozenProbePackage{
 #rows;#buffers;#modules;#root;#publication;#load;
 constructor(host,descriptorPin,reviewPins){
  need(host&&host.fs&&host.crypto&&typeof host.fs.readFileSync==='function'&&typeof host.require==='function','ORIGINAL_READ_HOST');validPin(descriptorPin);need(descriptorPin.path.startsWith(WORK),'DESCRIPTOR_IN_OWN_WORK');
  need(reviewPins&&Object.keys(reviewPins).sort().join(',')==='ARB,RQ','BOTH_INDEPENDENT_REVIEW_PINS');for(const p of Object.values(reviewPins)){validPin(p);need(p.path.startsWith(WORK),'REVIEWS_IN_OWN_WORK');}
  this.host=host;this._host=host;this._read=host.fs.readFileSync;this._hash=host.crypto.createHash;this._require=host.require;this.actor=process.pid;
  this.descriptorPin=JSON.parse(JSON.stringify(descriptorPin));this.reviewPins=JSON.parse(JSON.stringify(reviewPins));this._pins=JSON.stringify([this.descriptorPin,this.reviewPins]);
  this.failed=false;this.firstError=null;this.secondaryErrors=[];this.#rows=null;this.#buffers=new Map();this.#modules=new Map();this.rootLoaded=false;
  try{
   const raw=this.checkedRead(this.descriptorPin);this.descriptor=JSON.parse(raw.toString('utf8'));
   const d=this.descriptor;need(d&&Object.keys(d).sort().join(',')==='implementationSha256,invocation,modules,plan,protocol,rows,scope,storageCode,storageContract'&&d.protocol==='DSG_CAL_API_ROOT_PACKAGE_V1','DESCRIPTOR');
   need(Array.isArray(d.rows)&&d.rows.length>=1&&d.rows.length<=128,'BOUNDED_SOURCE_ROWS');let total=0;const rows=new Map();
   for(const row of d.rows){validPin(row);need(!rows.has(row.path.toLowerCase()),'SOURCE_PATH_ALIAS');rows.set(row.path.toLowerCase(),row);total+=row.byteLength;need(total<=268435456,'TOTAL_SOURCE_BYTES');}
   need(d.modules&&Object.keys(d.modules).sort().join(',')==='channel,common,parser,publication,root,storage','CLOSED_MODULE_SET');
   for(const [role,name] of Object.entries(MODULE_NAMES)){const p=d.modules[role];need(typeof p==='string'&&p.endsWith('/'+name)&&rows.has(p.toLowerCase()),'EXACT_PINNED_MODULE');}
   validPin(d.plan);need(d.plan.path.startsWith(WORK)&&rows.has(d.plan.path.toLowerCase())&&JSON.stringify(rows.get(d.plan.path.toLowerCase()))===JSON.stringify(d.plan),'PLAN_IN_REVIEWED_SOURCE_SET');
   need(d.scope&&d.scope.planSha256===d.plan.sha256&&d.scope.implementationSha256===d.implementationSha256,'PLAN_AND_IMPLEMENTATION_SCOPE');
   for(const p of [d.storageCode,d.storageContract]){validPin(p);need(p.path.startsWith(WORK)&&JSON.stringify(rows.get(p.path.toLowerCase()))===JSON.stringify(p),'PINNED_STORAGE_INPUT');}
   need(d.storageCode.path.endsWith('/storage-custody-helper.py.txt')&&d.storageContract.path.endsWith('/STORAGE-CONTRACT.json'),'STORAGE_FIXED_INPUT_ROLES');
   const currentPath=COMMON+'CURRENT.json';
   need(rows.get(currentPath.toLowerCase())?.path===currentPath,'CANONICAL_CURRENT_REQUIRED');
   this.#rows=rows;this._descriptor=JSON.stringify(d);this.verifyPythonClosure();this.assertCurrent();
  }catch(error){this.fail(error);throw error;}
 }
 fail(error){if(!this.failed)this.firstError=error;else if(error!==this.firstError)this.secondaryErrors.push(error);this.failed=true;}
 checkedRead(pin){
  validPin(pin);const raw=Buffer.from(this._read.call(this.host.fs,pin.path));need(raw.length===pin.byteLength&&this._hash.call(this.host.crypto,'sha256').update(raw).digest('hex')===pin.sha256,'PIN_CHANGED');return raw;
 }
 verifyPythonClosure(){
  const d=this.descriptor,inv=d.invocation;
  need(inv&&Array.isArray(inv.argv)&&inv.argv.length===9,'EXACT_INVOCATION');
  const lookup=(path,sha)=>{const row=this.#rows.get(String(path).toLowerCase());need(row&&row.path===path&&row.sha256===sha,'PYTHON_CLOSURE_SOURCE_NOT_PINNED');return this.checkedRead(row);};
  lookup(inv.argv[5],inv.argv[6]);const bm=JSON.parse(lookup(inv.argv[7],inv.argv[8]).toString('utf8'));
  need(bm.protocol==='DSG_NATIVE_BOOTSTRAP_MANIFEST_V1'&&bm.bootstrapSha256===inv.argv[6]&&bm.entrySha256==='5d30354c42a29d9bbfe693cbf01085086bf46403cf4763c5419caae19bf7f358'&&bm.entryModule==='tools.scientific_transients.probe_parent_run'&&bm.entryCallable==='run_parent'&&bm.sourcesManifestSha256===d.implementationSha256,'EXACT_PARENT_BOOTSTRAP_CONTRACT');
  lookup(bm.loaderPath,bm.loaderSha256);const sm=JSON.parse(lookup(bm.sourcesManifestPath,bm.sourcesManifestSha256).toString('utf8'));
  need(sm.protocol==='DSG_NATIVE_VERIFIED_SOURCES_V1'&&typeof sm.root==='string'&&sm.root.startsWith(WORK)&&!sm.root.includes('..')&&Array.isArray(sm.modules)&&sm.modules.length>=1&&sm.modules.length<=128,'VERIFIED_PYTHON_SOURCE_MANIFEST');
  const names=new Set();for(const module of sm.modules){
   need(module&&typeof module.path==='string'&&!module.path.includes('..')&&!module.path.startsWith('/')&&!module.path.includes('\\')&&typeof module.name==='string'&&!names.has(module.name),'CLOSED_PYTHON_MODULE_PATH');names.add(module.name);
   const path=sm.root+'/'+module.path,row=this.#rows.get(path.toLowerCase());need(row&&row.path===path&&row.sha256===module.sha256&&row.byteLength===module.byteLength,'PYTHON_MODULE_IN_COMPLETE_PACKAGE');
  }
  need(names.has(bm.entryModule),'PARENT_ENTRY_IN_SOURCE_MANIFEST');
 }
 assertCurrent(){
  try{
   need(!this.failed&&process.pid===this.actor&&this.host===this._host&&this.host.fs.readFileSync===this._read&&this.host.crypto.createHash===this._hash&&this.host.require===this._require&&JSON.stringify([this.descriptorPin,this.reviewPins])===this._pins,'ORIGINAL_PACKAGE_CONTEXT');
   this.checkedRead(this.descriptorPin);need(JSON.stringify(this.descriptor)===this._descriptor&&this.#rows,'ORIGINAL_DESCRIPTOR');
   // Never cache a validation verdict: every pinned source is reread/hashed.
   for(const row of this.#rows.values()){
    const raw=this.checkedRead(row);
    if(Object.values(this.descriptor.modules).includes(row.path)){
     need(raw.length<=1048576,'COMPILED_MODULE_BYTE_BOUND');
     if(this.#buffers.has(row.path))need(this.#buffers.get(row.path).equals(raw),'COMPILED_BUFFER_CHANGED');else this.#buffers.set(row.path,raw);
    }
   }
   const arb=this.checkedRead(this.reviewPins.ARB),rq=this.checkedRead(this.reviewPins.RQ);
   verifyReviews(arb,rq,this.descriptorPin.sha256,this.descriptor.scope.operationRef);
   coordinator.check(this.descriptor);
  }catch(error){this.fail(error);throw error;}
 }
 loadRoot(){
  try{
   this.assertCurrent();need(!this.rootLoaded,'ROOT_LOAD_CONSUMED');this.rootLoaded=true;const d=this.descriptor;
   const load=role=>{
    const p=d.modules[role];if(this.#modules.has(p))return this.#modules.get(p).exports;
    const b=this.#buffers.get(p);need(Buffer.isBuffer(b),'AUTHENTICATED_COMPILED_BUFFER');
    const module={exports:{}};this.#modules.set(p,module);
    const requireKnown=name=>{
     if(name.startsWith('./')){const match=Object.entries(MODULE_NAMES).find(([r,n])=>name==='./'+n);need(match,'UNKNOWN_LOCAL_MODULE');return load(match[0]);}
     need(name==='node:vm'||(role==='storage'&&['node:child_process','node:crypto','node:fs','node:readline'].includes(name)),'UNKNOWN_NATIVE_MODULE');return this._require(name);
    };
    vm.runInThisContext('(function(module,require){'+b.toString('utf8')+'\n})',{filename:p+':verified-buffer'})(module,requireKnown);return module.exports;
   };
   const {OriginalProbeRoot}=load('root'),{makeParser}=load('parser');
   const parser=makeParser(p=>{const row=this.#rows.get(p.toLowerCase());need(row&&row.path===p,'PARSER_SOURCE_NOT_PINNED');return this.checkedRead(row);},this.host.crypto);
   this.assertCurrent();this.#load=load;this.#root=new OriginalProbeRoot(this.host,d.scope,d.invocation,{parse:parser,verifyPackage:this.assertCurrent.bind(this),
    bindCoordinator:(operation,capture)=>coordinator.bind(this.descriptor,operation,capture),
    acquireStorage:async()=>{
     this.assertCurrent();
     const config=JSON.parse(this.checkedRead(d.storageContract).toString('utf8'));
     need(config&&Object.keys(config).sort().join(',')==='pins,protocol,status'&&config.protocol==='DSG_CAL_API_STORAGE_V1','STORAGE_CONTRACT_SCHEMA');
     need(config.status==='QUALIFIED','STORAGE_IDENTITY_NOT_QUALIFIED');
     need(config.pins?.work?.path==='O:/dsg-shared-runtime-v3'&&config.pins?.permanent?.path==='O:/dsg-shared-r4-permanent-v3'&&config.pins.work.device==='2927947086066889004'&&config.pins.permanent.device==='2927947086066889004','STORAGE_CONTRACT_PATH_OR_DEVICE');
     return load('storage').acquireStorageCustody(this.checkedRead(d.storageCode),config.pins);
    }});return this.#root;
  }catch(error){this.fail(error);throw error;}
 }

 async observeArchivedRelease(reservation){
  try{
   this.assertCurrent();
   const observation=await coordinator.observeArchivedRelease(this.descriptor,reservation);
   this.assertCurrent();
   return observation;
  }catch(error){this.fail(error);throw this.firstError;}
 }

 loadPublication(root){
  try{
   this.assertCurrent();need(root&&root===this.#root&&this.#load&&this.#publication===undefined,'SAME_ORIGINAL_ROOT_AND_SINGLE_PUBLICATION_OWNER');
   const {OwnedUiPublication}=this.#load('publication');
   this.#publication=new OwnedUiPublication(root,this.host.fs,this.host.crypto);return this.#publication;
  }catch(error){this.fail(error);throw error;}
 }
 };
}
module.exports={makeFrozenProbePackage};
