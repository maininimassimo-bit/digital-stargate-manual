'use strict';
const assert = require('node:assert/strict');

function assertTerminalControlLabel(label) {
    assert(typeof label === 'string' && label.length > 0 && label.length <= 256 &&
        label.trim() === label && !/[\u0000-\u001f\u007f\u2028\u2029]| Value: | ID: /.test(label),
        'signed terminal control label invalid');
    return label;
}

module.exports = {assertTerminalControlLabel};
