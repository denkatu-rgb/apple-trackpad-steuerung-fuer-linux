// SPDX-License-Identifier: GPL-2.0-or-later
// Explicit calibration protocol. The adapter is deliberately unimplemented:
// this module never reads screen contents, moves input or writes settings itself.
// A future compositor adapter must enforce focus, target and user-input guards
// atomically for capture and scroll. Every capture is in-memory target-only.
import {estimateShift, confirmDouble, proposeFactor} from './calibration.js';
const failure = (reason, changed = false) => ({ok: false, reason, changed});

function frameValid(f, target) {
    return f?.target === target && Number.isInteger(f.width) && Number.isInteger(f.height) &&
        f.width >= 24 && f.height >= 24 && f.width <= 1024 && f.height <= 1024 &&
        f.pixels instanceof Uint8Array && f.pixels.length === f.width*f.height;
}
export async function measureTarget(adapter, target, {axis='v', step=8, limit=48}={}) {
    if (!target || !['h','v'].includes(axis) || !Number.isFinite(step) || step<=0 || step>16)
        return failure('invalid-target-or-step');
    let modified = false;
    const valid = () => adapter.isSafe(target) === true;
    const frame = async () => {
        if (!valid()) return null;
        const f = await adapter.capture(target);
        return valid() && frameValid(f,target) ? f : null;
    };
    const delta = async amount => {
        if (!valid()) return false;
        // The adapter must independently verify target identity in the exact
        // scroll-dispatch operation; JS pre-check alone is not sufficient.
        return await adapter.scroll(target,axis,amount) === true;
    };
    const settled = async () => { await adapter.settle(target); return valid(); };
    try {
        if (!valid()) return failure('target-not-safe');
        const base=await frame();
        if (!base) return failure('invalid-frame');
        if (!await delta(step)) return failure('interrupted',true);
        modified=true;
        if (!await settled()) return failure('interrupted',modified);
        const first=await frame();
        if (!first || first.width!==base.width || first.height!==base.height)
            return failure('frame-changed',modified);
        const a=estimateShift(base.pixels,first.pixels,base.width,base.height,axis,limit);
        // Only restore after unambiguous measured displacement and while still
        // in the exact target. On ambiguity, stop and tell user view may differ.
        if (!a.ok) return failure(a.reason,modified);
        if (!await delta(-step) || !await settled()) return failure('restore-interrupted',modified);
        const restored=await frame();
        if (!restored || restored.width!==base.width || restored.height!==base.height ||
            !adapter.matchesBase(base,restored))
            return failure('restore-unconfirmed',modified);
        modified=false;
        if (!await delta(step*2)) return failure('interrupted',true);
        modified=true;
        if (!await settled()) return failure('interrupted',modified);
        const second=await frame();
        if (!second || second.width!==base.width || second.height!==base.height)
            return failure('frame-changed',modified);
        const b=estimateShift(base.pixels,second.pixels,base.width,base.height,axis,limit);
        if (!b.ok) return failure(b.reason,modified);
        if (!await delta(-step*2) || !await settled()) return failure('restore-interrupted',modified);
        const end=await frame();
        if (!end || end.width!==base.width || end.height!==base.height || !adapter.matchesBase(base,end))
            return failure('restore-unconfirmed',modified);
        modified=false;
        return confirmDouble(a,b);
    } catch (e) {
        return failure('adapter-error',modified);
    }
}
// No profile writes: caller displays recommendations for explicit confirmation.
// A batch is permitted only for the already-selected list of safe test targets.
export function compareTarget(reference, target, referenceFactor, targetFactor) {
    return proposeFactor(reference,target,referenceFactor,targetFactor);
}
