/* Publish the outcome in the admitted operation's private directory. */
function publishDrizzleLayoutReceipt(spec, host) {
    const handoff = spec.helper.handoff;
    const directory = handoff.slice(0, handoff.lastIndexOf("/") + 1);
    const terminal = directory + "terminal.json";
    const ready = directory + "terminal-ready.json";
    const demand = (ok, reason) => { if (!ok) throw Error(reason); };
    demand(host.verifyPrerequisites(spec) === true && host.verifyProcess(spec.context) === true,
        "terminal publication outside launch scope");
    demand(!File.exists(terminal) && !File.exists(ready), "terminal already present");
    const receipt = runDrizzlePipeLayoutSmoke(spec, host);
    demand(host.verifyProcess(spec.context) === true && !File.exists(terminal),
        "terminal collision or process changed");
    const encoded = JSON.stringify(receipt);
    const pin = host.hash(ByteArray.stringToUTF8(encoded));
    demand(/^[a-f0-9]{64}$/.test(pin), "invalid terminal digest");
    File.writeTextFile(terminal, encoded);
    const raw = File.readFile(terminal);
    demand(raw.length === encoded.length && host.hash(raw) === pin &&
        host.verifyProcess(spec.context) === true, "terminal readback or process changed");
    console.writeln(["DSG_BKL046_DRIZZLE_LAYOUT_TERMINAL_V2", receipt.reservation,
        receipt.descriptorSha256, receipt.bindingSha256, pin].join(" "));
    console.flush();
    demand(!File.exists(ready), "terminal ready record already present");
    File.writeTextFile(ready, JSON.stringify({reservation:receipt.reservation,
        descriptorSha256:receipt.descriptorSha256, receiptSha256:pin}));
    return receipt;
}
