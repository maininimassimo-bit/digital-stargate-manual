'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const {material,installedPins,checkedPhase,nativeAdapters}=require('./avvia.cjs');
const root=path.dirname(__dirname);
const compose=path.join(root,'BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210');
const input=()=>{
    const b64=raw=>raw.toString('base64');
    const fixture=b64(Buffer.from('{}'));
    return {
        science:{...Object.fromEntries(['subjectRaw','arbRaw','rqRaw','enrollmentRaw','ownerRaw']
            .map(key=>[key,fixture])),trustRaw:b64(fs.readFileSync(path.join(root,
                'BKL046-MARS-DECam-Identita-V4-20261210','trust-candidato.json')))},
        composition:{manifestRaw:b64(fs.readFileSync(path.join(compose,'manifest-candidato.json'))),
            subjectRaw:fixture,arbRaw:fixture,rqRaw:fixture,enrollmentBindingRaw:fixture},
        release:{manifestRaw:b64(fs.readFileSync(path.join(__dirname,'manifest-rilascio.json'))),
            subjectRaw:fixture,arbRaw:fixture,rqRaw:fixture,enrollmentBindingRaw:fixture},
    };
};
const wire=row=>Buffer.from(JSON.stringify(row));
const initial=input();
assert.throws(()=>material(wire({...initial,command:'unexpected'})),/DECAM_OPERATOR_ENTRY_SCHEMA/);
const malformed=input();
malformed.science.trustRaw='e30=\n';
assert.throws(()=>material(wire(malformed)),/DECAM_OPERATOR_ENTRY_PACKET/);
const drift=input();
drift.composition.manifestRaw=Buffer.from('{}').toString('base64');
assert.throws(()=>material(wire(drift)),/DECAM_OPERATOR_ENTRY_COMPOSITION/);
const {chain,composition}=material(wire(initial));
Object.assign(chain,installedPins());
const adapter=nativeAdapters(chain,path.join(root,'unused-subject-fixture.json'));
adapter.close();
assert.equal(typeof adapter.options.reader.bind,'function');
assert.equal(typeof adapter.options.spawnParent,'function');
assert.equal(typeof adapter.options.attachWire,'function');
assert.equal(typeof adapter.options.armExit,'function');
const ticket={pid:1234,hwnd:5678,session:1,creationFiletime:'1234'};
assert.equal(checkedPhase(ticket,{...ticket,status:'HELD'},'HELD').pid,ticket.pid);
assert.throws(()=>checkedPhase(ticket,{...ticket,status:'HELD',creationFiletime:'4321'},'HELD'),
    /DECAM_OPERATOR_ENTRY_WINDOW_IDENTITY/);
assert.throws(()=>checkedPhase(ticket,{...ticket,status:'EXIT',originalHandleVerified:true,windowGone:false,
    exitCode:0,exitFiletime:'1239'},'EXIT'),/DECAM_OPERATOR_ENTRY_WINDOW_EXIT/);
const admission=path.join('K:/DigitalStarGate/pixinsight-coordination-20261114-r1','state','active.json');
const before=fs.existsSync(admission);
const result=spawnSync(process.execPath,[path.join(__dirname,'avvia.cjs')],{
    input:wire(initial),encoding:'utf8',timeout:20000,windowsHide:true,
});
assert.equal(result.status,13,result.stderr);
assert.match(result.stderr,/DECAM_OPERATOR_ENTRY_INSTALLATION/);
assert.equal(fs.existsSync(admission),before);
console.log(JSON.stringify({actualInstalledPinsMeasured:Object.keys(installedPins()).length,
    actualNativeAdaptersLoaded:true,nativeParentRequiresFd3:true,alteredCompositionRefused:true,
    wrongWindowIdentityRefused:true,unconfirmedWindowExitRefused:true,
    absentInstallationReceiptRefused:true,candidateManifestBytes:composition.manifestRaw.length,
    productionNativeParentStarted:false,canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
