import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const BASE = 'O:/BKL046-Drizzle-pacchetto-rilascio-v5/build-a/candidate/runtime';
const SUBJECT = '204065407e021ab5ae3a302df9a5e0157a8db6fb35227fa0ebcdf8d9ea63a6b2';
const PINS = {
    'witness_ready.cjs': 'aaa04d13fef7044390d7022fd950edf661372e692ef1205f414158974b46729f',
    'witness_process.cjs': '61874eb041d52ecda71311293f6401720e33e462bd7fcf297dedce42839d2f79',
    'Bkl046Witness.exe': '3457cb95c9c03332cf9e69d735b7b097bfa676c448e40aaf2a0b9cbfcf390344',
};

export async function probe(sky, session) {
    if (sky.target !== 'windows' || !Number.isSafeInteger(session) || session <= 0) {
        throw new Error('Sessione grafica Windows richiesta');
    }
    for (const [leaf, expected] of Object.entries(PINS)) {
        const digest = createHash('sha256').update(await readFile(path.join(BASE, leaf))).digest('hex');
        if (digest !== expected) throw new Error('File del testimone difforme');
    }
    const require = createRequire(pathToFileURL(BASE + '/'));
    const {withReadinessWitness} = require('./witness_process.cjs');
    const {observeReadinessWitness} = require('./witness_ready.cjs');
    const executable = path.normalize(path.join(BASE, 'Bkl046Witness.exe'));
    const app = 'process:' + executable;
    const options = {executable, sha256: PINS['Bkl046Witness.exe'], app, session};
    const initialBinding = await withReadinessWitness(options, async inspect => {
        const original = await inspect();
        const windows = (await sky.list_windows()).filter(window =>
            String(window.id) === original.hwnd && window.title === original.title);
        if (windows.length !== 1 || windows[0].app !== app) throw new Error('Finestra testimone non univoca');
        const window = await sky.get_window({id: windows[0].id, app: windows[0].app});
        const state = await sky.get_window_state({window, include_screenshot: true, include_text: true});
        const last = await inspect();
        if (last.hwnd !== original.hwnd || last.pid !== original.pid ||
                last.creationFiletime !== original.creationFiletime) throw new Error('Identità del testimone variata');
        return {windowsMatched: windows.length, sameWindow: String(state.window.id) === original.hwnd,
            sameTitle: state.window.title === original.title, hasAccessibility: !!state.accessibility?.tree,
            captures: state.screenshots?.length ?? 0, appIdStable: state.window.app === app};
    });
    const results = [];
    for (let trial = 1; trial <= 2; trial++) {
        const times = [];
        let observed = false;
        let error = null;
        try {
            observed = await withReadinessWitness(options, inspect =>
                observeReadinessWitness(sky, inspect, () => {
                    const time = Date.now();
                    times.push(time);
                    return time;
                }));
        } catch (failure) {
            error = failure.message;
        }
        results.push({trial, observed, error,
            elapsedMs: times.length > 1 ? times.at(-1) - times[0] : null});
    }
    return {schema: 'BKL046_DRIZZLE_REAL_COMPUTER_USE_WITNESS_V1', session, candidateSha256: SUBJECT,
        witnessPins: PINS, initialBinding: {...initialBinding, normalExit: true}, results,
        productionProviderEnrolled: false, admissionRequested: false, pixInsightStarted: false};
}
