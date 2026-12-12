(() => {
    'use strict';
    const plan = __BOUND_PLAN__;
    if (plan.mode !== "SIMULATION_ONLY" || typeof DSGOfflineWitness === "undefined" || DSGOfflineWitness !== true)
        throw Error("PJSR_WITNESS_REHEARSAL_ONLY");
    if (File.exists(plan.receiptPath))
        throw Error("PJSR_WITNESS_RECEIPT_EXISTS");

    const result = {
        schema: "BKL046_XDRZ_DQ_PJSR_RECEIPT_V1",
        fixtureSha256: plan.fixtureSha256,
        planSha256: plan.planSha256,
        build: CoreApplication.versionBuild,
        terminal: "INCOMPLETE",
        observations: []
    };

    function read(window, size, points) {
        const image = window.mainView.image;
        if (image.width !== size || image.height !== size || image.numberOfChannels !== 1)
            throw Error("PJSR_WITNESS_GEOMETRY");
        const values = new Float32Array(size * size);
        image.getSamples(values, new Rect(0, 0, size, size), 0);
        return points.map(([x, y]) => {
            if (!Number.isInteger(x) || !Number.isInteger(y) || x < 0 || y < 0 || x >= size || y >= size)
                throw Error("PJSR_WITNESS_COORDINATE");
            const v = values[y * size + x];
            if (!Number.isFinite(v))
                throw Error("PJSR_WITNESS_NONFINITE");
            return v;
        });
    }

    function integrate(entry) {
        if (ImageWindow.windows.length !== 0)
            throw Error("PJSR_WITNESS_FOREIGN_WINDOW");
        const p = new DrizzleIntegration;
        p.inputData = entry.sidecars.map(file => [true, file, ""]);
        p.scale = entry.scale;
        p.dropShrink = 0.7;
        p.kernelFunction = DrizzleIntegration.Kernel_Square;
        p.kernelGridSize = 16;
        p.originX = 0;
        p.originY = 0;
        p.enableCFA = false;
        p.enableRejection = entry.variant !== "unmasked";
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
        if (p.executeGlobal() !== true)
            throw Error("PJSR_WITNESS_INTEGRATION_FAILED");
        if (!p.integrationImageId || !p.weightImageId || p.integrationImageId === p.weightImageId)
            throw Error("PJSR_WITNESS_WINDOW_IDENTITIES");
        const image = ImageWindow.windowById(p.integrationImageId);
        const weight = ImageWindow.windowById(p.weightImageId);
        if (!image || !weight || image.isNull || weight.isNull)
            throw Error("PJSR_WITNESS_MISSING_WINDOW");
        try {
            if (ImageWindow.windows.length !== 2)
                throw Error("PJSR_WITNESS_UNEXPECTED_WINDOW");
            const size = 33 * entry.scale;
            const values = read(image, size, entry.points);
            const weights = read(weight, size, entry.points);
            if (weights.some(w => w <= 0))
                throw Error("PJSR_WITNESS_ZERO_WEIGHT");
            return {scale: entry.scale, case: entry.variant, outputPixels: entry.points, values, weights};
        } finally {
            try {
                image.forceClose();
            } finally {
                weight.forceClose();
            }
        }
    }

    function checkControl(entry, observation) {
        const divisor = observation.weights[observation.weights.length - 1];
        const control = entry.control;
        const expectedDivisor = control[control.length - 1].weight;
        for (let i = 0; i !== control.length; ++i) {
            if (Math.abs(observation.values[i] - control[i].value) > 1e-6 ||
                Math.abs(observation.weights[i] / divisor - control[i].weight / expectedDivisor) > 1e-6)
                throw Error("PJSR_WITNESS_ORIGIN_OR_BASELINE");
        }
    }

    try {
        if (result.build !== plan.build)
            throw Error("PJSR_WITNESS_BUILD");
        if (plan.cases.length !== 6)
            throw Error("PJSR_WITNESS_PLAN");
        for (const entry of plan.cases) {
            const observation = integrate(entry);
            result.observations.push(observation);
            if (entry.variant !== "activeBit")
                checkControl(entry, observation);
        }
        if (ImageWindow.windows.length !== 0)
            throw Error("PJSR_WITNESS_UNCLOSED_WINDOW");
        result.terminal = "COMPLETE";
    } catch (error) {
        result.error = String(error);
    }
    if (File.exists(plan.receiptPath))
        throw Error("PJSR_WITNESS_RECEIPT_COLLISION");
    File.writeTextFile(plan.receiptPath, JSON.stringify(result));
})();
