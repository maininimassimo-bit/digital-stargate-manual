"use strict";
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");

const PREFIX = "DSG_BKL046_DRIZZLE_LAYOUT_TERMINAL_V2";
const hash = bytes => createHash("sha256").update(bytes).digest("hex");

function createTerminalObserver({observe, inspectOriginal, readReceipt, now = Date.now}) {
    return async function readTerminal(ticket) {
        const original = await inspectOriginal(ticket);
        assert.equal(original.hwnd, ticket.hwnd);
        assert.deepEqual(original.context, ticket.context);
        const sample = await observe(ticket);
        const {observation, payloads, reviewed} = sample;
        assert.deepEqual(observation.context, ticket.context);
        assert.equal(observation.osWindowHandle, ticket.hwnd);
        assert.equal(observation.cuaWindowId, ticket.hwnd);
        assert.equal(reviewed.binding.windowId, ticket.hwnd);
        assert(observation.engineIdle && observation.imagesOpen === 0 &&
            observation.unsavedDocumentsOpen === 0 && observation.activeDialogs === 0,
            "original window state unresolved");
        const observed = Date.parse(observation.observedUTC);
        const fresh = () => assert(Number.isFinite(observed) && observed >= ticket.started &&
            now() >= observed && now() < ticket.expires && now() - observed <= 20000,
            "terminal console observation expired");
        fresh();
        assert(Buffer.isBuffer(payloads.frame) && payloads.frame.length > 0 &&
            hash(payloads.frame) === reviewed.binding.frameSha256, "different reviewed window frame");
        assert(Buffer.isBuffer(payloads.console) && payloads.console.length > 0 &&
            payloads.console.length <= 65536, "terminal console extent");
        const text = payloads.console.toString("utf8");
        assert(payloads.console.equals(Buffer.from(text, "utf8")), "terminal console encoding");
        const lines = text.split(/\r?\n/).filter(line => line.includes(PREFIX));
        const receipt = await readReceipt(ticket);
        assert(Buffer.isBuffer(receipt) && receipt.length > 0 && receipt.length <= 4096,
            "terminal receipt extent");
        const pin = hash(receipt);
        const {reservation, descriptorSha256, bindingSha256} = ticket.context;
        assert.deepEqual(lines, [[PREFIX, reservation, descriptorSha256, bindingSha256, pin].join(" ")],
            "console marker differs from the original receipt binding");
        assert.deepEqual(await inspectOriginal(ticket), original, "original window identity changed");
        fresh();
        return {receiptSha256:pin, consoleSha256:hash(payloads.console),
            frameSha256:hash(payloads.frame), console:Buffer.from(payloads.console), observedUTC:observation.observedUTC};
    };
}

module.exports = {createTerminalObserver};
