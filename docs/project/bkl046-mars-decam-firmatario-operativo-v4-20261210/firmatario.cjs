'use strict';

const { spawnSync } = require('node:child_process');
const { createHash } = require('node:crypto');
const { readFileSync } = require('node:fs');
const path = require('node:path');

const PYTHON = 'C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const PYTHON_SHA = 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const TOKEN = path.resolve(__dirname, '../BKL046-MARS-DECam-Token-Operatore-V4-20261210/token_operatore.py');
const TOKEN_SHA = 'd41210d6230f988ed18a0cab5fa44ae8afffe9de220ea35a6d00d64a05afb7a2';
const CUSTODY = 'O:/BKL046-MARS-PJSR-chiave-servizio-v370/chiave.cjs';
const CUSTODY_SHA = '04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5';
const VAULT = path.resolve(__dirname, '../BKL046-MARS-DECam-Custodia-Operatore-V4-20261210/custodia-operatore.cjs');
const VAULT_SHA = '8d50d88fce98db29ca1d40cec0c7a8ba2ed3f5cb1c9f02844713fd757d29804f';
const ISSUER = path.resolve(__dirname, '../BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/collega.cjs');
const ISSUER_SHA = '67e0be4ee00d2177abf680dd8229b5d0f0eb3354e5c9a999dae58e731aab75ce';

function need(value, reason) {
    if (!value) throw new Error(reason);
}

function pinned(file, expected) {
    const raw = readFileSync(file);
    need(createHash('sha256').update(raw).digest('hex') === expected, 'DECAM_OPERATING_ISSUER_PIN');
    return raw;
}

function inheritedTokenCheck() {
    const source = pinned(TOKEN, TOKEN_SHA);
    pinned(PYTHON, PYTHON_SHA);
    const loader = ['import sys',
        'name=sys.argv[1]',
        'scope={"__name__":"pinned_token","__file__":name}',
        'exec(compile(sys.stdin.buffer.read(),name,"exec"),scope)',
        'scope["require_current_token"]()',
        'print("DECAM_OPERATOR_TOKEN_OK")',
    ].join('\n');
    return () => {
        const answer = spawnSync(PYTHON, ['-I', '-S', '-B', '-c', loader, TOKEN], {
            input: source, timeout: 5000, maxBuffer: 16384, windowsHide: true, encoding: 'utf8',
        });
        return answer.status === 0 && answer.error === undefined
            && answer.stdout.trim() === 'DECAM_OPERATOR_TOKEN_OK';
    };
}

function bindReviewedCustody({ checkService, openCustody, ...observations }) {
    need(typeof checkService === 'function' && typeof openCustody === 'function',
        'DECAM_OPERATING_ISSUER_CONFIGURATION');
    pinned(ISSUER, ISSUER_SHA);
    const { makeReviewedIssuer } = require(ISSUER);
    let sign, failed = false;
    const check = () => need(checkService() === true, 'DECAM_OPERATING_ISSUER_SERVICE');
    const issue = makeReviewedIssuer({ ...observations, signCustodied(payload) {
        check();
        sign ??= openCustody();
        need(typeof sign === 'function', 'DECAM_OPERATING_ISSUER_CUSTODY');
        const signature = sign(payload);
        check();
        return signature;
    } });
    return (request, signal) => {
        need(!failed, 'DECAM_OPERATING_ISSUER_FENCED');
        try {
            check();
            const packet = issue(request, signal);
            check();
            return packet;
        } catch (error) {
            failed = true;
            throw error;
        }
    };
}

function bindOperatingIssuer({ trustObservation, checkService, ...observations }) {
    need(trustObservation?.status === 'ATTESTED' && typeof checkService === 'function',
        'DECAM_OPERATING_ISSUER_ATTESTATION');
    const token = inheritedTokenCheck();
    const checked = () => checkService() === true && token();
    need(checked(), 'DECAM_OPERATING_ISSUER_SERVICE');
    return bindReviewedCustody({
        ...observations, checkService: checked,
        openCustody() {
            pinned(VAULT, VAULT_SHA);
            pinned(CUSTODY, CUSTODY_SHA);
            const { bindInstalledOperator } = require(VAULT);
            const { bindKeyCustody } = require(CUSTODY);
            return bindInstalledOperator({
                chain: observations.chain, trustObservation, bindKeyCustody, python: PYTHON,
            });
        },
    });
}

module.exports = { bindOperatingIssuer, bindReviewedCustody };
