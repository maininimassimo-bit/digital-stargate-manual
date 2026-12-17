'use strict';
const assert = require('node:assert/strict');

// Keep the independently observed fixture facts in the same realm as the
// CommonJS peer that deserializes the signed request.
function bindFixtureInspection(inspect, context) {
    const observedContext = JSON.parse(JSON.stringify(context));
    return async function inspectBoundFixture(ticket) {
        assert.deepEqual(ticket.context, observedContext);
        const observedIdentity = JSON.parse(JSON.stringify(await inspect()));
        return {...observedIdentity, context: observedContext};
    };
}

module.exports = {bindFixtureInspection};
