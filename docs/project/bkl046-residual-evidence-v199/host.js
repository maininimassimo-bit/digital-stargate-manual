/* Native adapter for the Phase A layout stub. The supervisor owns the mailbox. */
function runFrozenDrizzleLayout(root, launchNonce, descriptorSha256) {
    const require = (ok, reason) => { if (!ok) throw Error(reason); };
    const hex = /^[0-9a-f]{64}$/;
    require(/^O:\/BKL046-Drizzle-pipe-smoke-[A-Za-z0-9-]+$/.test(root) &&
        hex.test(launchNonce) && hex.test(descriptorSha256), "invalid launcher scope");
    const digest = value => String(new CryptographicHash(256).hash(
        value instanceof ByteArray ? value : new ByteArray(value)).toHex()).toLowerCase();
    let sequence = 0;
    function exchange(action, payload, timeout) {
        const index = ++sequence;
        const request = root + "/supervisor-" + index + "-request.json";
        const response = root + "/supervisor-" + index + "-response.json";
        require(!File.exists(request) && !File.exists(response), "stale supervisor mailbox");
        const body = JSON.stringify({sequence:index, action, launchNonce, descriptorSha256, payload});
        const pin = digest(ByteArray.stringToUTF8(body));
        File.writeTextFile(request, body);
        const deadline = Date.now() + timeout;
        while (!File.exists(response)) {
            require(Date.now() < deadline && !console.abortRequested, "supervisor exchange stopped");
            System.msleep(20);
        }
        require(Date.now() < deadline, "supervisor response expired");
        const raw = File.readFile(response);
        require(raw.length > 0 && raw.length <= 8192, "supervisor response extent");
        const reply = JSON.parse(raw.utf8ToString());
        require(reply.sequence === index && reply.requestSha256 === pin && reply.ok === true,
            "supervisor response does not belong to this request");
        return reply.value;
    }

    const spec = exchange("boot", {}, 10000);
    require(spec && spec.context.descriptorSha256 === descriptorSha256 && spec.launchNonce === launchNonce &&
        spec.helper.entry === root + "/endpoint.cjs" && spec.helper.handoff === root + "/handoff.json",
        "boot response scope differs");
    const scoped = JSON.stringify(spec.context);
    let scratch;
    return publishDrizzleLayoutReceipt(spec, {
        hash:digest,
        verifyPrerequisites: candidate => candidate === spec,
        verifyProcess: context => JSON.stringify(context) === scoped &&
            exchange("verify-process", {context}, 5000) === true,
        awaitHelperHandoff: (context, pid, helperSha256, nonce, timeout) =>
            exchange("helper-handoff", {context, pid, helperSha256, nonce}, timeout),
        bindView(context, id, window) {
            require(JSON.stringify(context) === scoped && !scratch && id === "DSG_BKL046_F32_LAYOUT",
                "unexpected scratch view");
            scratch = window;
            return launchNonce;
        },
        sameView: (context, id, token, window) => JSON.stringify(context) === scoped &&
            id === "DSG_BKL046_F32_LAYOUT" && token === launchNonce && scratch === window,
    });
}
