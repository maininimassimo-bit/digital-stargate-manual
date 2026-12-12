#engine v8
(() => {
    "use strict";
    const files = __BOUND_PLAN__;
    const operationId = "BKL046_N11B_COMBINED_WITNESS_NATIVE_001";
    const witnessMode = files.testOnly ? "REPLICA" : "NATIVE_CAPTURE";
    if (files.testOnly && (typeof DSGN11BWitnessReplica === "undefined" || DSGN11BWitnessReplica !== true))
        throw Error("WITNESS_REPLICA_ONLY");

    function digest(path) {
        return new CryptographicHash(CryptographicHash.SHA256).hash(File.readFile(path)).toHex();
    }

    function visualCode(role, reservation, entry, receipt) {
        const fields = ["BKL046-N11B-VISUAL-V2", role, reservation, entry];
        if (role === "DONE") fields.push(receipt);
        const visualHash = new CryptographicHash(CryptographicHash.SHA256)
            .hash(ByteArray.stringToUTF8(fields.join("\n"))).toHex();
        const digits = (BigInt("0x" + visualHash.slice(0, 16)) % 1000000000000000000n).toString().padStart(18, "0");
        return "DSG " + digits.slice(0, 6) + " " + digits.slice(6, 12) + " " + digits.slice(12);
    }

    function object(path) {
        return JSON.parse(File.readTextFile(path));
    }

    function check(ok, error) {
        if (!ok) throw Error(error);
    }

    function keys(value, expected) {
        return value && JSON.stringify(Object.keys(value).sort()) === JSON.stringify(expected.slice().sort());
    }

    const plan = object(files.plan);
    const activation = plan.activation;
    check(CoreApplication.versionBuild === plan.build && plan.build === 1719,
          "WITNESS_PLAN");
    check(keys(activation,["reservation","activeSha256","originalSha256"]) &&
          /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(activation.reservation) &&
          activation.reservation !== "fe07f35f-ab77-430a-87b7-a529f2187768" &&
          /^[0-9a-f]{64}$/.test(activation.activeSha256) &&
          /^[0-9a-f]{64}$/.test(activation.originalSha256), "WITNESS_ACTIVATION_SCOPE");

    function waitingGate() {
        const base = files.state + "/";
        const activePath = base + "active.json";
        const originalPath = base + activation.reservation + "-original.json";
        const acquiredPath = base + activation.reservation + "-acquired.json";
        check(File.exists(activePath) && File.exists(originalPath) && File.exists(acquiredPath) &&
              !File.exists(base + activation.reservation + "-released.json") &&
              digest(activePath) === activation.activeSha256 && digest(acquiredPath) === activation.activeSha256 &&
              digest(originalPath) === activation.originalSha256,"WITNESS_WAIT_REGISTRY");
        const active = object(activePath);
        check(active.operation === operationId && active.milestone === "BKL-046" &&
              active.protocol === "DSG_PI_SERIAL_V1" && active.reservation === activation.reservation,
              "WITNESS_WAIT_RESERVATION");
    }

    waitingGate();
    check(plan.output.endsWith("/receipt.json"), "WITNESS_CONSOLE_PATH");
    const directory = plan.output.slice(0, -"receipt.json".length);
    const transcript = directory + "console.bin";
    const seal = directory + "console-evidence.json";
    check(!File.exists(transcript) && !File.exists(seal), "WITNESS_CONSOLE_COLLISION");
    check(typeof console.beginLog === "function" && typeof console.endLog === "function",
          "WITNESS_CONSOLE_API");
    console.beginLog();
    let logging = true;
    try {
        console.writeln("DSG_N11B_WAIT " + activation.reservation + " " + digest(files.entry));
        console.writeln(visualCode("WAIT", activation.reservation, digest(files.entry)));
        console.flush();
        const waiting = new ElapsedTime;
        while (!File.exists(files.ticket)) {
            check(waiting.value < 15,"WITNESS_TICKET_TIMEOUT");
            waitingGate();
            CoreApplication.processEvents();
            System.msleep(100);
        }
        check(waiting.value < 15,"WITNESS_TICKET_TIMEOUT");
        waitingGate();
        const ticket = object(files.ticket);
        check(keys(ticket, ["schema","mode","binding","activeSha256","originalSha256","originalParent"]) &&
              ticket.schema === "BKL046_N11B_RUNTIME_TICKET_V1" && ticket.mode === witnessMode, "WITNESS_TICKET_SCOPE");
        const bind = ticket.binding;
        const owner = ticket.originalParent;
        check(bind.reservation === activation.reservation && ticket.activeSha256 === activation.activeSha256 &&
              ticket.originalSha256 === activation.originalSha256, "WITNESS_ACTIVATION_TICKET");
        check(keys(bind, ["operation","reservation","pid","session","imageSha256","creationFiletime",
              "manifestSha256","planSha256","entrySha256","stageSha256"]) && bind.operation === operationId &&
              /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(bind.reservation) &&
              bind.reservation !== "fe07f35f-ab77-430a-87b7-a529f2187768" &&
              Number.isInteger(bind.pid) && bind.pid > 0 && Number.isInteger(bind.session) && bind.session > 0 &&
              /^[1-9][0-9]+$/.test(bind.creationFiletime) &&
              keys(owner, ["pid","callerPid","creationFiletime"]) &&
              Number.isInteger(owner.pid) && Number.isInteger(owner.callerPid) &&
              owner.pid > 0 && owner.callerPid > 0 && /^[1-9][0-9]+$/.test(owner.creationFiletime),
              "WITNESS_TICKET_IDENTITY");
        const ticketPin = digest(files.ticket);
        const stage = object(files.stage);
        const manifestSha = "61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150";
        check(stage.operation === operationId && stage.schema === "BKL046_N11B_WITNESS_STAGE_V1" &&
              stage.build === plan.build && stage.pixInsightSha256 === bind.imageSha256 &&
              bind.imageSha256 === "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943" &&
              stage.geometryArchiveSha256 === plan.geometryArchive &&
              stage.dqArchiveSha256 === plan.dqFixture &&
              stage.planSha256 === bind.planSha256 && stage.entrySha256 === bind.entrySha256 &&
              bind.manifestSha256 === manifestSha && digest(files.manifest) === manifestSha &&
              digest(files.plan) === bind.planSha256 && digest(files.entry) === bind.entrySha256 &&
              digest(files.stage) === bind.stageSha256, "WITNESS_STAGE_PIN");

        function gate() {
            const base = files.state + "/";
            const activePath = base + "active.json";
            const acquiredPath = base + bind.reservation + "-acquired.json";
            const originalPath = base + bind.reservation + "-original.json";
            const releasedPath = base + bind.reservation + "-released.json";
            check(File.exists(activePath) && File.exists(acquiredPath) && File.exists(originalPath) &&
                  !File.exists(releasedPath) && digest(activePath) === ticket.activeSha256 &&
                  digest(acquiredPath) === ticket.activeSha256 && digest(originalPath) === ticket.originalSha256 &&
                  digest(files.ticket) === ticketPin, "WITNESS_R4_RECORD_PIN");
            const active = object(activePath);
            const original = object(originalPath);
            // Keep the 64-bit time in its serialized decimal form. JS Number would round it.
            const match = /"creationFiletime"\s*:\s*([1-9][0-9]*)\s*[,}]/.exec(File.readTextFile(originalPath));
            check(active.protocol === "DSG_PI_SERIAL_V1" && active.milestone === "BKL-046" &&
                  active.operation === operationId && active.reservation === bind.reservation &&
                  original.pid === owner.pid && original.callerPid === owner.callerPid && match &&
                  match[1] === owner.creationFiletime &&
                  new Set([owner.pid,owner.callerPid,bind.pid,active.coordinatorPid]).size === 4,
                  "WITNESS_R4_IDENTITY");
        }

        check(CoreApplication.versionBuild === plan.build && plan.build === 1719 && plan.operations.length === 8,
              "WITNESS_PLAN");
        check(!File.exists(plan.output), "WITNESS_RECEIPT_EXISTS");
        gate();
        for (const [file, pin] of Object.entries(plan.assets))
            check(digest(file) === pin, "WITNESS_ASSET_PIN");

        function samples(window, operation, weight) {
            const image = window.mainView.image;
            const size = 33 * operation.scale;
            if (image.width !== size || image.height !== size || image.numberOfChannels !== 1)
                throw Error("WITNESS_IMAGE_GEOMETRY");
            const values = new Float32Array(size * size);
            image.getSamples(values, new Rect(0, 0, size, size), 0);
            const result = [];
            for (const y of operation.y) {
                for (const x of operation.x) {
                    if (!Number.isInteger(x) || !Number.isInteger(y) || x < 0 || y < 0 || x >= size || y >= size)
                        throw Error("WITNESS_ADDRESS");
                    const val = values[y * size + x];
                    if (!Number.isFinite(val) || (weight ? val <= 0 : val < 0 || val > 1))
                        throw Error("WITNESS_SAMPLE_RANGE");
                    result.push(val);
                }
            }
            return result;
        }

        function integrate(operation) {
            if (ImageWindow.windows.length !== 0)
                throw Error("WITNESS_FOREIGN_WINDOW");
            const p = new DrizzleIntegration;
            p.inputData = operation.inputs.map(file => [true, file, ""]);
            p.scale = operation.scale;
            p.dropShrink = .7;
            p.kernelFunction = DrizzleIntegration.Kernel_Square;
            p.kernelGridSize = 16;
            p.originX = p.originY = 0;
            p.enableRejection = operation.rejection;
            p.enableCFA = false;
            p.enableImageWeighting = false;
            p.enableSurfaceSplines = false;
            p.enableLocalDistortion = false;
            p.enableLocalNormalization = false;
            p.enableAdaptiveNormalization = false;
            p.useROI = false;
            p.useLUT = false;
            p.truncateOnOutOfRange = false;
            p.closePreviousImages = false;
            p.noGUIMessages = true;
            p.showImages = false;
            p.onError = DrizzleIntegration.Abort;
            try {
                if (p.executeGlobal() !== true)
                    throw Error("WITNESS_INTEGRATION_FAILED");
                if (!p.integrationImageId || !p.weightImageId || p.integrationImageId === p.weightImageId)
                    throw Error("WITNESS_WINDOW_IDENTITIES");
                const image = ImageWindow.windowById(p.integrationImageId);
                const weight = ImageWindow.windowById(p.weightImageId);
                if (!image || !weight || image.isNull || weight.isNull || ImageWindow.windows.length !== 2)
                    throw Error("WITNESS_WINDOW_COUNT");
                const size = 33 * operation.scale;
                return {
                    scale: operation.scale,
                    shape: [size, size],
                    x: operation.x,
                    y: operation.y,
                    values: samples(image, operation, false),
                    weights: samples(weight, operation, true)
                };
            } finally {
                // The window set was empty before executing the process.
                for (const window of Array.from(ImageWindow.windows))
                    window.forceClose();
            }
        }

        // Expose the transcript only after the ticket, original records and assets were verified.
        console.show();
        gate();
        const geometry = [];
        const dq = [];
        for (const operation of plan.operations) {
            const row = integrate(operation);
            if (operation.family === "geometry")
                geometry.push(row);
            else {
                row.case = operation.variant;
                dq.push(row);
            }
        }
        if (ImageWindow.windows.length !== 0 || File.exists(plan.output))
            throw Error("WITNESS_RECEIPT_COLLISION");
        gate();
        for (const [file, pin] of Object.entries(plan.assets))
            check(digest(file) === pin, "WITNESS_ASSET_PIN");
        File.writeTextFile(plan.output, JSON.stringify({
            schema: "BKL046_N11B_COMBINED_WITNESS_CAPTURE_V1",
            mode: witnessMode,
            build: plan.build,
            binding: bind,
            geometryFixture: plan.geometryFixture,
            dqFixture: plan.dqFixture,
            geometry,
            dq
        }));
        gate();
        const receiptSha256 = digest(plan.output);
        console.writeln("DSG_N11B_DONE " + bind.reservation + " " + bind.entrySha256 + " " + receiptSha256);
        console.writeln(visualCode("DONE", bind.reservation, bind.entrySha256, receiptSha256));
        console.flush();
        logging = false;
        const bytes = console.endLog();
        check(bytes && Number.isInteger(bytes.length) && bytes.length > 0 && bytes.length <= 262144,
              "WITNESS_CONSOLE_SIZE");
        const transcriptSha256 = new CryptographicHash(CryptographicHash.SHA256).hash(bytes).toHex();
        gate();
        check(!File.exists(transcript) && !File.exists(seal), "WITNESS_CONSOLE_COLLISION");
        File.writeFile(transcript, bytes);
        check(digest(transcript) === transcriptSha256 && digest(plan.output) === receiptSha256,
              "WITNESS_CONSOLE_READBACK");
        gate();
        check(!File.exists(seal), "WITNESS_CONSOLE_COLLISION");
        File.writeTextFile(seal, JSON.stringify({
            schema: "BKL046_N11B_CONSOLE_EVIDENCE_V1",
            mode: witnessMode,
            binding: bind,
            receiptSha256,
            transcriptSha256,
            transcriptBytes: bytes.length
        }));
    } finally {
        if (logging)
            console.endLog();
    }
})();
