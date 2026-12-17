'use strict';

const HASH=/^[a-f0-9]{64}$/;
const NONCE=/^[a-f0-9]{32}$/;
const SID=/^S-1-5-21-(?:[0-9]+-){3}[0-9]+$/;
function need(ok,label){if(!ok)throw Error(label);}
function nativeParent(launcher){
    const {imageSha256,...facts}=launcher;
    return {facts,imageSha256};
}

function bindRun({readAuthority,observeIdentity,policy,startBridge,startController,runNative,controller}){
    need([readAuthority,observeIdentity,policy,startBridge,startController,runNative].every(fn=>typeof fn==='function'),
         'DECAM_ADMIN_SESSION_CONFIG');
    let entered=false;
    return async function run(options,{usage,operatorSid,signal}){
        need(!entered,'DECAM_ADMIN_SESSION_ONCE');
        const live=()=>need(!signal?.aborted,'DECAM_ADMIN_SESSION_CANCELLED');
        live();
        entered=true;
        const reviewed=readAuthority(options.chain);
        need(NONCE.test(reviewed?.enrollment?.sessionNonce)&&HASH.test(reviewed?.subjectSha256),
             'DECAM_ADMIN_SESSION_AUTHORITY');
        const {launcher,userSid}=observeIdentity();
        need(launcher?.pid===process.pid&&launcher.session>0&&SID.test(userSid)&&operatorSid===userSid,
             'DECAM_ADMIN_SESSION_LOCAL_OPERATOR');
        const policySha256=policy();
        need(HASH.test(policySha256),'DECAM_ADMIN_SESSION_POLICY');
        const prepare=()=>{
            live();
            reviewed.recheckComposition?.();
            live();
        };
        prepare();
        const bridge=await startBridge({parent:launcher,nonce:reviewed.enrollment.sessionNonce,signal});
        let failed=false;
        try{
            prepare();
            const config=Object.freeze({
                nonce:reviewed.enrollment.sessionNonce,policySha256,subjectSha256:reviewed.subjectSha256,
                launcher,bridge:bridge.facts,userSid,composition:reviewed.composition,
            });
            const server=await startController({controller,config,signal});
            live();
            need(server?.session===launcher.session&&server.pid!==launcher.pid,'DECAM_ADMIN_SESSION_CONTROLLER');
            await bridge.bind(server);
            prepare();

            async function send(invoke,input){
                const combined=signal&&input.signal?AbortSignal.any([signal,input.signal]):signal??input.signal;
                need(!combined?.aborted,'DECAM_ADMIN_SESSION_CANCELLED');
                prepare();
                const receipt=await invoke({...input,signal:combined});
                need(!combined?.aborted,'DECAM_ADMIN_SESSION_CANCELLED');
                return receipt;
            }

            const result=await runNative({
                ...options,
                spawnParent(...args){
                    prepare();
                    return options.spawnParent(...args);
                },
                attachWire(original,handle, ...rest){
                    prepare();
                    return options.attachWire(original,async (...args)=>{
                        live();
                        const reply=await handle(...args);
                        live();
                        return reply;
                    },...rest);
                },
            },{
                parent:nativeParent(launcher),
                startDeployment(input){return send(bridge.startDeployment,input);},
                startOperator(input){return send(bridge.startOperator,input);},
                policySha256,usage,operatorSid,signal,
            });
            live();
            return result;
        }catch(error){
            failed=true;
            throw error;
        }finally{
            await bridge.close().catch(error=>{if(!failed)throw error;});
        }
    };
}
module.exports={bindRun,nativeParent};
