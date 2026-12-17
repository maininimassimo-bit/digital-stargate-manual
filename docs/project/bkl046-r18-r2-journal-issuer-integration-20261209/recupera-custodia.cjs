'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');

const protocol='DSG_R18_RQ_CUSTODY_INTENT_BUNDLE_FIXTURE_V1';
const encode=value=>Buffer.from(JSON.stringify(value,Object.keys(value).sort()));
const hash=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');

function binary(encoded,limit,minimum=1) {
    assert(typeof encoded==='string','RQ_CUSTODY_BUNDLE_BASE64');
    const raw=Buffer.from(encoded,'base64');
    assert(raw.length>=minimum && raw.length<=limit && raw.toString('base64')===encoded,
        'RQ_CUSTODY_BUNDLE_BASE64');
    return raw;
}

function prepare(intent,launch,anchor,sign) {
    const seal=sign(encode({protocol,contextSha256:anchor,intentSha256:hash(intent),launchSha256:hash(launch)}));
    return encode({protocol,intent:intent.toString('base64'),launch:launch.toString('base64'),
        seal:seal.toString('base64')});
}

function open(raw,anchor,witnessKey,custodianPublic,custody) {
    assert(raw.length>0&&raw.length<=8192,'RQ_CUSTODY_BUNDLE_LENGTH');
    const item=JSON.parse(raw.toString('utf8'));
    assert(encode(item).equals(raw),'RQ_CUSTODY_BUNDLE_NONCANONICAL');
    assert.deepEqual(Object.keys(item),['intent','launch','protocol','seal'],'RQ_CUSTODY_BUNDLE_FIELDS');
    assert(item.protocol===protocol,'RQ_CUSTODY_BUNDLE_PROTOCOL');
    const intent=binary(item.intent,4096);
    const launch=binary(item.launch,700);
    const seal=binary(item.seal,64,64);
    const claim=encode({protocol,contextSha256:anchor,intentSha256:hash(intent),launchSha256:hash(launch)});
    assert(crypto.verify(null,claim,witnessKey,seal),'RQ_CUSTODY_BUNDLE_SEAL');
    const {body}=custody.decode(launch);
    const {protocol: launchProtocol, ...observed}=body;
    assert(launchProtocol===custody.protocol,'RQ_CUSTODY_BUNDLE_PROTOCOL');
    custody.verify(launch,custodianPublic,{...observed,contextSha256:anchor});
    return intent;
}

module.exports={open,prepare};
