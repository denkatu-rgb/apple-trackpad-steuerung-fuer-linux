import {measureTarget,compareTarget} from './measurement-sequence.js';
const W=128,H=180;
function make(yoff=0,mode='texture') {
    const data=new Uint8Array(W*H);
    for(let y=0;y<H;y++) for(let x=0;x<W;x++){
        const a=x,b=y+yoff;
        let h=(Math.imul(Math.floor(b/2),0x9e3779b1)^Math.imul(Math.floor(a/3),0x85ebca77))>>>0;
        h=Math.imul(h^(h>>>16),0x7feb352d)>>>0;
        data[y*W+x]=mode==='blank'?128:(h^(h>>>16))>>>24;
    } return data;
}
function assert(x,m){if(!x)throw Error(m);}
function backend({gain=1, mode='texture', failAt=0, drift=0}={}) {
    let scroll=0, calls=[], captures=0, safe=true;
    return {
        isSafe(t){return t==='approved'&&safe},
        async capture(t){captures++; if(failAt===captures)safe=false;return {target:t,width:W,height:H,pixels:make(scroll,mode)}},
        async scroll(t,axis,amt){if(!this.isSafe(t))throw Error('wrong target');calls.push(amt);scroll+=Math.round(amt*gain)+(amt<0?drift:0);return true},
        async settle(){},
        matchesBase(base,end){return base.pixels.every((x,i)=>x===end.pixels[i])},
        state(){return {scroll,calls,captures}}
    };
}
const a=backend({gain:1.5});
const r=await measureTarget(a,'approved');
assert(r.ok && r.pixelsPerStep===12,'valid pair');
assert(a.state().scroll===0 && a.state().calls.join(',')==='8,-8,16,-16','restore after both arms');
const b=backend({gain:1});
const s=await measureTarget(b,'approved');
assert(s.ok && compareTarget(r,s,1,1).factor===1.5,'reference ratio');
const c=backend({failAt:2});const rc=await measureTarget(c,'approved');
assert(!rc.ok && rc.changed && c.state().calls.length===1,'stop on focus loss without restoration');
const d=backend({mode:'blank'});const rd=await measureTarget(d,'approved');
assert(!rd.ok && d.state().calls.length===1,'ambiguous stop');
const e=backend({drift:2});const re=await measureTarget(e,'approved');
assert(re.reason==='restore-unconfirmed'&&e.state().calls.length===2,'unconfirmed restoration stops second trial');
const f=backend();assert(!(await measureTarget(f,'other')).ok&&f.state().calls.length===0,'unapproved target no input');
const g=backend();assert(!(await measureTarget(g,'approved',{step:32})).ok&&g.state().calls.length===0,'bounded input');
print('8 Protokollprüfungen erfolgreich (virtueller Testadapter; kein echter Bildschirm- oder Eingabezugriff).');
