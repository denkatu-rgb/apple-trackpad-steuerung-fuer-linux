// SPDX-License-Identifier: GPL-2.0-or-later
// Tracky: local-only image displacement math for an explicitly initiated calibration.
// This module never captures the screen, injects inputs, writes files or modifies settings.
function fail(reason) { return {ok: false, reason}; }

export function estimateShift(before, after, width, height, axis = 'v', limit = 48) {
    if (!Number.isInteger(width) || !Number.isInteger(height) ||
        width < 24 || height < 24 || width > 1024 || height > 1024 ||
        before?.length !== width * height || after?.length !== width * height ||
        !['v', 'h'].includes(axis) || !Number.isInteger(limit) || limit < 4 || limit > 128)
        return fail('invalid-input');
    const along = axis === 'v' ? height : width;
    const across = axis === 'v' ? width : height;
    // Compare the same interior band for every candidate (no boundary preference).
    const edge = limit + 2;
    if (along - 2 * edge < 20)
        return fail('insufficient-area');
    const samples = [];
    let variance = 0, sum = 0;
    const pos = (a, b) => axis === 'v' ? a * width + b : b * width + a;
    for (let a = edge; a < along - edge; a += 2) {
        for (let b = 4; b < across - 4; b += 3) {
            // Weight edges rather than uniform background. Samples are luminance bytes.
            const p = pos(a, b);
            const prev = pos(a - 1, b);
            const gradient = Math.abs(before[p] - before[prev]);
            if (gradient < 12)
                continue;
            const value = before[p];
            samples.push([a, b, value, before[prev]]);
            sum += value;
            variance += value * value;
        }
    }
    if (samples.length < 50 || variance / samples.length - (sum / samples.length) ** 2 < 64)
        return fail('insufficient-texture');
    const scores = [];
    for (let shift = -limit; shift <= limit; shift++) {
        let error = 0, consistent = 0;
        for (const [a, b, value, previous] of samples) {
            const e = (Math.abs(value - after[pos(a - shift, b)]) +
                Math.abs(previous - after[pos(a - shift - 1, b)])) / 2;
            // Cap outliers (cursor, small UI overlays), but demand widespread agreement.
            error += Math.min(e, 64);
            if (e <= 12) consistent++;
        }
        scores.push({shift, error: error / samples.length, agreement: consistent / samples.length});
    }
    scores.sort((a, b) => a.error - b.error);
    const best = scores[0];
    const rival = scores.find(s => Math.abs(s.shift - best.shift) > 1);
    if (!rival || best.error > 12 || best.agreement < .80 || rival.error - best.error < 2.5)
        return fail('ambiguous-or-changing-content');
    if (Math.abs(best.shift) < 3 || Math.abs(best.shift) >= limit - 1)
        return fail('zero-or-out-of-range');
    return {ok: true, shift: best.shift, agreement: best.agreement, error: best.error};
}

// A second independent attempt must move approximately twice as far.
export function confirmDouble(first, second, relativeTolerance = 0.15) {
    if (!first?.ok || !second?.ok || !Number.isFinite(first.shift) || !Number.isFinite(second.shift) ||
        !Number.isFinite(relativeTolerance) || relativeTolerance < 0 || relativeTolerance > .25 ||
        Math.sign(first.shift) !== Math.sign(second.shift) || Math.abs(first.shift) < 3)
        return fail('invalid-pair');
    const a = Math.abs(first.shift), b = Math.abs(second.shift);
    if (Math.abs(b - 2 * a) > Math.max(2, 2 * a * relativeTolerance))
        return fail('non-linear-or-boundary');
    return {ok: true, pixelsPerStep: (a + b / 2) / 2};
}

// Same synthetic gesture command in reference and target. Existing profile factors
// apply at the Wayland recipient. The observed reference already contains its factor;
// remove the target factor to estimate its native response. Keep a relative ratio
// so a later change to the reference can be propagated. No settings are written.
export function proposeFactor(reference, target, referenceFactor = 1, targetFactor = 1) {
    if (!reference?.ok || !target?.ok || [reference.pixelsPerStep, target.pixelsPerStep, referenceFactor, targetFactor]
        .some(v => !Number.isFinite(v) || v <= 0) || referenceFactor < .1 || referenceFactor > 3 ||
        targetFactor < .1 || targetFactor > 3)
        return fail('invalid-measurement');
    const factor = reference.pixelsPerStep / target.pixelsPerStep * targetFactor;
    if (!Number.isFinite(factor) || factor < .1 || factor > 3)
        return fail('outside-supported-profile-range');
    return {ok: true, factor: Math.round(factor * 1000) / 1000,
        ratioToReference: factor / referenceFactor};
}
