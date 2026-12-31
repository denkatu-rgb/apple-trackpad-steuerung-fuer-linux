import {estimateShift, confirmDouble, proposeFactor} from './calibration.js';
function assert(condition, message) { if (!condition) throw new Error(message); }
const W = 120, H = 180, maxShift = 42;
function make(kind = 'distinct', dx = 0, dy = 0) {
    const buf = new Uint8Array(W * H);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
        const a = x + dx, b = y + dy;
        if (kind === 'blank') buf[y * W + x] = 128;
        else if (kind === 'repeat') buf[y * W + x] = (Math.floor(b / 4) % 2) ? 235 : 20;
        else {
            // deterministic pseudo-text-like texture with distinct rows and columns
            let h = (Math.imul(Math.floor(b / 2), 0x9e3779b1) ^ Math.imul(Math.floor(a / 3), 0x85ebca77)) >>> 0;
            h = Math.imul(h ^ (h >>> 16), 0x7feb352d) >>> 0;
            h = Math.imul(h ^ (h >>> 15), 0x846ca68b) >>> 0;
            buf[y * W + x] = (h ^ (h >>> 16)) >>> 24;
        }
    }
    return buf;
}
const base = make();
const v1 = estimateShift(base, make('distinct', 0, 12), W, H, 'v', maxShift);
const v2 = estimateShift(base, make('distinct', 0, 24), W, H, 'v', maxShift);
assert(v1.ok && v1.shift === 12, JSON.stringify(v1));
assert(v2.ok && v2.shift === 24, JSON.stringify(v2));
assert(confirmDouble(v1, v2).pixelsPerStep === 12, 'double');
const negative = estimateShift(base, make('distinct', 0, -13), W, H, 'v', maxShift);
assert(negative.ok && negative.shift === -13, 'negative');
const h1 = estimateShift(base, make('distinct', -11, 0), W, H, 'h', 25);
assert(h1.ok && h1.shift === -11, 'horizontal');
assert(!estimateShift(base, base, W, H, 'v', maxShift).ok, 'zero');
assert(!estimateShift(make('blank'), make('blank'), W, H, 'v', maxShift).ok, 'blank');
assert(!estimateShift(make('repeat'), make('repeat', 0, 12), W, H, 'v', maxShift).ok, 'repeat');
assert(!confirmDouble(v1, negative).ok, 'opposite');
assert(!confirmDouble(v1, {ok:true,shift:17}).ok, 'nonlinear');
assert(proposeFactor({ok:true,pixelsPerStep:24},{ok:true,pixelsPerStep:12}).factor === 2, 'ratio');
assert(proposeFactor({ok:true,pixelsPerStep:24},{ok:true,pixelsPerStep:12},2,.5).factor === 1, 'current factor');
assert(!proposeFactor({ok:true,pixelsPerStep:100},{ok:true,pixelsPerStep:1}).ok, 'bounds');
assert(proposeFactor({ok:true,pixelsPerStep:24},{ok:true,pixelsPerStep:12},2,.5).ratioToReference === .5, 'reference inheritance');
const noisy = make('distinct', 0, 12);
for (let y=65; y<75; y++) for(let x=24;x<40;x++) noisy[y*W+x]=255;
assert(estimateShift(base,noisy,W,H,'v',maxShift).shift===12,'small overlay');
assert(!estimateShift(base,make('distinct',0,42),W,H,'v',maxShift).ok,'beyond range');
assert(!estimateShift(base,make('distinct', 20, 12),W,H,'v',maxShift).ok,'other content');
print('16 Kalibrierungsprüfungen erfolgreich (synthetische Bilddaten; keine Bildschirmaufnahme).');
