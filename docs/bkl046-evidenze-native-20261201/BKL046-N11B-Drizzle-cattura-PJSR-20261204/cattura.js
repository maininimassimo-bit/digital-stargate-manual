(() => {
    "use strict";
    const plan = __BOUND_PLAN__;
    if (typeof DSGN11BOfflineReplica === "undefined" || DSGN11BOfflineReplica !== true)
        throw Error("REPLICA_ONLY");
    const witness = plan.witness;
    if (witness.status !== "COMPLETE" || witness.mode !== "SYNTHETIC_WITNESS" ||
        witness.build !== plan.build || witness.addressing !== "detector")
        throw Error("WITNESS_SCOPE");
    if (CoreApplication.versionBuild !== plan.build || plan.arms.length !== 32)
        throw Error("PLAN_SCOPE");
    if (File.exists(plan.output))
        throw Error("RECEIPT_EXISTS");

    function point(pixel, width, height) {
        const [x, y] = pixel;
        if (!Number.isInteger(x) || !Number.isInteger(y) || x < 0 || y < 0 || x >= width || y >= height)
            throw Error("GRID_ADDRESS");
        return y * width + x;
    }

    function samples(window, pixels, geometry, positive) {
        const {width, height} = witness;
        const image = window.mainView.image;
        if (image.width !== width || image.height !== height || image.numberOfChannels !== 1)
            throw Error("WINDOW_GEOMETRY");
        const values = new Float32Array(width * height);
        image.getSamples(values, new Rect(0, 0, width, height), 0);
        const [cx, cy] = geometry.outputCenterPixel;
        const [wx, wy] = witness.outputCenterPixel;
        const [left, top] = [wx - cx, wy - cy];
        point([left, top], width, height);
        point([left + geometry.logicalWidth - 1, top + geometry.logicalHeight - 1], width, height);
        return pixels.map(([x, y]) => {
            point([x, y], geometry.logicalWidth, geometry.logicalHeight);
            const value = values[point([x + left, y + top], width, height)];
            if (!Number.isFinite(value) || (positive ? value <= 0 : value < 0 || value > 1))
                throw Error("SAMPLE_RANGE");
            return value;
        });
    }

    function integrate(entry) {
        if (ImageWindow.windows.length !== 0)
            throw Error("FOREIGN_WINDOW");
        const p = new DrizzleIntegration;
        p.inputData = [[true, entry.sidecar, ""]];
        p.scale = 2;
        p.dropShrink = entry.row.pixfrac;
        p.kernelFunction = DrizzleIntegration.Kernel_Square;
        p.kernelGridSize = 16;
        p.originX = 0;
        p.originY = 0;
        p.enableCFA = false;
        p.enableRejection = true;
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
                throw Error("INTEGRATION_FAILED");
            if (!p.integrationImageId || !p.weightImageId || p.integrationImageId === p.weightImageId)
                throw Error("WINDOW_IDENTITIES");
            const image = ImageWindow.windowById(p.integrationImageId);
            const weight = ImageWindow.windowById(p.weightImageId);
            if (!image || !weight || image.isNull || weight.isNull || ImageWindow.windows.length !== 2)
                throw Error("WINDOWS_MISSING_OR_EXTRA");
            const row = entry.row;
            return Object.assign({}, row, {
                values: samples(image, row.pixels, row.geometry, false),
                weights: samples(weight, row.pixels, row.geometry, true)
            });
        } finally {
            // Before executeGlobal the offline workspace was empty.
            for (const window of Array.from(ImageWindow.windows))
                window.forceClose();
        }
    }

    const observations = plan.arms.map(integrate);
    if (ImageWindow.windows.length !== 0 || File.exists(plan.output))
        throw Error("RECEIPT_OR_WINDOW_COLLISION");
    File.writeTextFile(plan.output, JSON.stringify({
        schema: "BKL046_N11B_DRIZZLE_CAPTURE_V1",
        captureMode: "REPLICA",
        build: plan.build,
        archiveSha256: plan.archiveSha256,
        planSha256: plan.planSha256,
        oracleSha256: plan.oracleSha256,
        witnessSha256: plan.witnessSha256,
        rejectionAddressing: witness.addressing,
        observations
    }));
})();