// Test process. Receives synthetic public receipts via parent IPC only.
import {consumeReviews} from './campaign_custody.mjs';
if (process.send) {
    process.once('message', ({input,crashAt}) => {
        let n = 0;
        const clock = () => {
            if (++n === crashAt) process.exit(37);
            return 1100;
        };
        try {
            const result = consumeReviews({...input,clock});
            process.exit(result.launchAuthorized === false && result.admissionRequested === false ? 0 : 2);
        } catch (error) {
            process.exit(error.message === 'S1_CUSTODY_UNCONFIRMED_NO_RETRY' ? 1 : 3);
        }
    });
    process.send('ready');
}
