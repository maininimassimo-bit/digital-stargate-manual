'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');

const [stage, oracleFile, out] = process.argv.slice(2);
const plan = JSON.parse(fs.readFileSync(path.join(stage, 'plan.json')));
const oracle = JSON.parse(fs.readFileSync(oracleFile)).syntheticWitness;
const entry = fs.readFileSync(path.join(stage, 'entry.js'), 'utf8');

function simulate(mode, fault) {
    const windows = new Map();
    const writes = [];
    let called = 0;
    let closed = 0;
    let existed = false;
    if (fault === 'foreign') windows.set('foreign', {foreign: true});
    class Integration {
        executeGlobal() {
            const index = called++;
            const expected = plan.cases[index];
            assert.deepEqual(Array.from(this.inputData, row => row[1]), expected.sidecars);
            assert.equal(this.scale, expected.scale);
            assert.equal(this.enableRejection, expected.variant !== 'unmasked');
            assert.equal(this.enableCFA, false);
            assert.equal(this.originX, 0);
            assert.equal(this.originY, 0);
            assert.equal(this.dropShrink, .7);
            assert.equal(this.kernelFunction, 0);
            if (fault === 'integration' && index === 4) return false;
            const size = 33 * this.scale;
            const predictions = oracle.find(x => x.scale === expected.scale).probes;
            const truth = expected.variant === 'activeBit' ? mode : 'ignored';
            const inject = (weight, x) => {
                if (fault === 'shape' && !weight && index === 0) return 32;
                const f = predictions[x].models[truth];
                if (fault === 'baseline' && index === 1 && x === 0 && !weight) return .123;
                if (fault === 'reserved' && index === 2 && x === 0 && !weight) return .321;
                if (fault === 'zero' && index === 0 && x === 1 && weight) return 0;
                if (fault === 'nan' && index === 0 && x === 0 && !weight) return NaN;
                return weight ? f.weight * (index + 2) : f.value;
            };
            const add = (id, weight) => {
                windows.set(id, {isNull: false, forceClose() { closed++; windows.delete(id); },
                    mainView:{image:{
                        width: fault === 'shape' && !weight && index === 0 ? 32 : size,
                        height:size, numberOfChannels:1,
                        getSamples(output) {
                            for (const [j,p] of expected.points.entries()) {
                                output[p[1]*size+p[0]] = inject(weight,j);
                            }
                        },
                    }},
                });
            };
            this.integrationImageId = 'intensity';
            this.weightImageId = 'weight';
            add(this.integrationImageId, false);
            add(this.weightImageId, true);
            if (fault === 'unexpected' && index === 0) windows.set('foreign', {foreign: true});
            return true;
        }
    }
    Integration.Kernel_Square = 0;
    Integration.Abort = 0;
    const context = {
        DrizzleIntegration: Integration, CoreApplication: {versionBuild: fault === 'build' ? 1706 : 1719},
        Rect: class {},
        ImageWindow: {get windows() { return Array.from(windows.values()); }, windowById: k => windows.get(k)},
        File: {exists(file) {
            assert.equal(file,plan.receiptPath);
            const first = !existed;
            existed = true;
            return fault === 'existing' || (!first && fault === 'collision');
        }, writeTextFile(file, text) {
            assert.equal(file,plan.receiptPath);
            writes.push(JSON.parse(text));
        }},
    };
    if (fault !== 'unauthorized') context.DSGOfflineWitness = true;
    try {
        vm.runInNewContext(entry,context,{timeout:1000});
    } catch (error) {
        return {throwMessage: String(error), called, closed, writes, foreignPreserved: windows.has('foreign')};
    }
    return {called,closed,writes,foreignPreserved:windows.has('foreign')};
}

const runs = [];
for (const mode of ['detector','reference','ignored']) {
    const a=simulate(mode,'');
    assert.equal(a.called,6);
    assert.equal(a.closed,12);
    assert.equal(a.writes.length,1);
    assert.equal(a.writes[0].terminal,'COMPLETE');
    fs.writeFileSync(path.join(out,mode+'.json'),JSON.stringify(a.writes[0]),{flag:'wx'});
    runs.push({case: mode, collected: true});
}
for (const [fault,reason,called,closed] of [
    ['build','BUILD',0,0],['foreign','FOREIGN_WINDOW',0,0],['shape','GEOMETRY',1,2],
    ['unexpected','UNEXPECTED_WINDOW',1,2],['baseline','ORIGIN_OR_BASELINE',2,4],
    ['reserved','ORIGIN_OR_BASELINE',3,6],['zero','ZERO_WEIGHT',1,2],['nan','NONFINITE',1,2],
    ['integration','INTEGRATION_FAILED',5,8],
]) {
    const a=simulate('detector',fault);
    assert.equal(a.called,called);
    assert.equal(a.closed,closed);
    assert.equal(a.writes[0].terminal,'INCOMPLETE');
    assert.match(a.writes[0].error,new RegExp(reason));
    if (['foreign','unexpected'].includes(fault)) assert.equal(a.foreignPreserved,true);
    runs.push({case:fault, rejected:true, invoked:called, closed});
}
for (const [fault,reason,called] of [
    ['unauthorized','REHEARSAL_ONLY',0], ['existing','RECEIPT_EXISTS',0], ['collision','RECEIPT_COLLISION',6],
]) {
    const a=simulate('detector',fault);
    assert.match(a.throwMessage,new RegExp(reason));
    assert.equal(a.writes.length,0);
    assert.equal(a.called,called);
    runs.push({case:fault,rejected:true,invoked:called});
}
console.log(JSON.stringify({simulation:true,fixtureSha256:plan.fixtureSha256,runs}));

