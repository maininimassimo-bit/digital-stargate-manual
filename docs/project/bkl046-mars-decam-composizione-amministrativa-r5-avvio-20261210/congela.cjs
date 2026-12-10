'use strict';
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const {encode,measurement,REQUIRED}=require('./verifica.cjs');
const root=path.dirname(__dirname);
const productionComponents={
    completeSession:['Composizione-Amministrativa-R5-Avvio-20261210','sessione-completa.cjs'],
    compositionVerifier:['Composizione-Amministrativa-R5-Avvio-20261210','verifica.cjs'],
    administrativeVerifier:['Composizione-Amministrativa-R5-Avvio-20261210','verifica-amministrativa.cjs'],
    controllerBootChannel:['Composizione-Amministrativa-R5-Avvio-20261210','canale-avvio.py'],
    controllerBootBridge:['Composizione-Amministrativa-R5-Avvio-20261210','ponte-avvio.py'],
    controllerBootEntry:['Composizione-Amministrativa-R5-Avvio-20261210','ingresso.py'],
    controllerBootLauncher:['Composizione-Amministrativa-R5-Avvio-20261210','avvio-controllore.cjs'],
    nativeParentArchive:['Bootstrap-Padre-V4-R2-20261210','launcher-sorgenti.zip'],
    nativeParentManifest:['Bootstrap-Padre-V4-R2-20261210','manifest-candidato.json'],
    operatorInstallManifest:['Pacchetto-SCM-R5-Scadenze-20261210','manifest-installazione.json'],
    operatorRuntimeArchive:['Pacchetto-SCM-R5-Scadenze-20261210','runtime.zip'],
    operatorControl:['Pacchetto-SCM-R5-Scadenze-20261210','controllo.py'],
    operatorVerifier:['Pacchetto-SCM-R5-Scadenze-20261210','verifica-richiesta.cjs'],
    operatorDispatcher:['Pacchetto-SCM-R5-Scadenze-20261210','dispatcher.py'],
    operatorNativeBudget:['Pacchetto-SCM-R5-Scadenze-20261210','budget-nativo.json'],
    operatorActivation:['Operatore-Amministrativo-R5-Scadenze-20261210','avvia-scm.py'],
    operatorDelivery:['Operatore-Amministrativo-R5-Scadenze-20261210','consegna-protetta.py'],
    operatorInstaller:['Operatore-Amministrativo-R5-Scadenze-20261210','installa-inattivo.py'],
    deploymentRuntimeManifest:['Deployment-SCM-R5-Scadenze-20261210','manifest-runtime.json'],
    deploymentRuntimeArchive:['Deployment-SCM-R5-Scadenze-20261210','deployment-runtime.zip'],
    deploymentInstaller:['Installazione-Avvio-Deployment-R5-Scadenze-20261210','installa-inattivo.py'],
    deploymentActivation:['Installazione-Avvio-Deployment-R5-Scadenze-20261210','avvia-deployment.py'],
    adminController:['Composizione-Amministrativa-R5-Avvio-20261210','controllore.py'],
    adminChannel:['Canale-Controllore-R5-20261210','canale.py'],
    adminBridge:['Ponte-Controllore-R5-20261210','ponte.py'],
    adminTransport:['Ponte-Controllore-R5-20261210','trasporto.cjs'],
    launcherIdentity:['Composizione-Amministrativa-R5-Avvio-20261210','identita-launcher.py'],
    launcherSession:['Sessione-Controllore-R5-R2-20261210','sessione.cjs'],
    launcher:['Preparazione-SCM-R5-20261210','launcher.cjs'],
    launcherGate:['Preparazione-SCM-R5-20261210','sessione.cjs'],
    launcherSender:['Preparazione-SCM-R5-20261210','consegna.cjs'],
    launcherPreparation:['Preparazione-SCM-R5-20261210','avvio-scm.cjs'],
    launchAuthority:['Preparazione-SCM-R5-20261210','canale.cjs'],
    launcherProcessAcl:['Accesso-Launcher-SCM-R5-20261210','launcher.cjs'],
    liveTrustObserver:['Attestazione-Servizio-R5-20261210','collega.cjs'],
};
const files=REQUIRED.slice().sort().map(id=>{
    const relative='BKL046-MARS-DECam-'+productionComponents[id].join('/');
    const bytes=fs.readFileSync(path.join(root,relative));
    return {id,path:relative,sha256:crypto.createHash('sha256').update(bytes).digest('hex'),size:bytes.length};
});
const raw=encode({schema:'BKL046_DECAM_SCM_COMPOSITION_V1',operation:'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',
    host:'DSG-SHARED',files});
const recovered=measurement({root,manifestRaw:raw,requiredIds:REQUIRED});
const target=path.join(__dirname,'manifest-candidato.json');
if(fs.existsSync(target)){
    if(!raw.equals(fs.readFileSync(target)))throw Error('DECAM_COMPOSITION_CANDIDATE_EXISTS');
}else fs.writeFileSync(target,raw,{flag:'wx'});
console.log(JSON.stringify({manifestSha256:recovered.manifestSha256,measuredFiles:files.length}));
