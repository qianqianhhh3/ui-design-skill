import assert from 'node:assert/strict';
import { continuousRect, cornerProfile } from './assets/continuous-corners.mjs';

const sub = (a, b) => a.map((v, i) => v - b[i]);
const len = a => Math.hypot(...a);
const cross = ([x, y], [u, v]) => x * v - y * u;
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-8, `${a} != ${b}`);
function endpoint(a, b, c, tangent, curvature) {
  // First three control points in traversal order, including reversed cubics.
  const u = sub(b, a), v = sub(c, b);
  assert.ok(len(u) > 0);
  near(len(sub(u.map(x => x / len(u)), tangent)), 0);
  near((2 / 3) * cross(u, v) / len(u) ** 3, curvature);
}

let count = 0;
for (const [w, h] of [[36,36], [310,48], [48,310], [240.25,150.5], [640,480]]) {
  const limit = Math.min(w, h) / 2;
  for (const r of [1, 10, limit * .6, limit * .75, limit * .99, limit]) {
    const {points: p, radius, hasArc} = cornerProfile(w, h, r);
    assert.ok(p[0][0] >= -w / 2 - 1e-9 && p[7][1] <= h / 2 + 1e-9);
    for (let i = 1; i < 8; i++) {
      assert.ok(sub(p[i], p[i-1]).every(x => x >= -1e-9), 'backtracking');
    }
    endpoint(p[0], p[1], p[2], [1, 0], 0);
    endpoint(p[7], p[6], p[5], [0, -1], 0);
    const chord = len(sub(p[4], p[3]));
    const angle = Math.PI / 4 - Math.asin(chord / (2 * radius));
    if (!hasArc) near(chord, 0);
    endpoint(p[3], p[2], p[1], [-Math.cos(angle), -Math.sin(angle)], -1 / radius);
    endpoint(p[4], p[5], p[6], [Math.sin(angle), Math.cos(angle)], 1 / radius);
    const path = continuousRect(w, h, r);
    assert.equal(path.match(/C/g).length, 8);
    assert.equal((path.match(/A/g) || []).length, hasArc ? 4 : 0);
    assert.doesNotMatch(path, /NaN|Infinity/);
    count++;
  }
  assert.equal(continuousRect(w,h,Infinity), continuousRect(w,h,limit));
  assert.equal(continuousRect(w,h,-1), continuousRect(w,h,0));
}
assert.equal(continuousRect(0,80,8), '');
assert.equal(continuousRect(NaN,80,8), '');
console.log(`PASS: ${count} corner profiles, G2 joins, bounds and degenerate inputs`);
