// SPDX-License-Identifier: Apache-2.0
// Adapted from Kyant0/Capsule G2ContinuityProfile.kt and G2Continuity.kt
// (3ceaaae1f9bb3c43872ede38d0b462985377b76d). See LICENSE-Capsule.txt.
// Changes: equal-radius SVG output, shared end curvature for constrained
// corners, independent per-axis extension, and optional DOM observation.

const extension = 0.5286651;
const clamp = x => Math.max(0, Math.min(1, x));

// A canonical corner turns clockwise from the top edge to the right edge.
// Coordinates are relative to the top-right vertex, in CSS pixels.
export function cornerProfile(width, height, r) {
  const room = side => clamp((side / (2 * r) - 1) / extension);
  const xRoom = room(width), yRoom = room(height);
  const ratio = Math.min(xRoom, yRoom);
  const extra = extension * (0.75 + 0.25 * ratio);
  const angle = Math.PI / 4 * (1 - (5 / 9) * ratio);
  const radius = r / (1 + 0.0732051 * ratio);
  const center = r - (r - radius) * Math.SQRT1_2;
  const sin = Math.sin(angle), cos = Math.cos(angle);
  const x = radius * sin - center, y = center - radius * cos;
  // P0, P1, P2 are collinear. Solve P2 for tangency, P1 for k = 1/radius.
  const handle = y / sin;
  const p2 = x - handle * cos;
  const p1 = p2 - 1.5 * handle ** 2 / (radius * sin);
  const points = [
    [-r * (1 + extra * xRoom), 0], [p1, 0], [p2, 0], [x, y],
    [-y, -x], [0, -p2], [0, -p1], [0, r * (1 + extra * yRoom)]
  ];
  return { points, radius, hasArc: ratio > 0 };
}

export function continuousRect(width, height, requestedRadius) {
  if (![width, height].every(n => Number.isFinite(n) && n > 0)) return '';
  const r = Math.min(Number(requestedRadius) || 0, width / 2, height / 2);
  if (r <= 0) return `M0 0H${width}V${height}H0Z`;
  const commands = [];
  for (let i = 0; i < 4; i++) {
    const { points, radius, hasArc } = i % 2
      ? cornerProfile(height, width, r) : cornerProfile(width, height, r);
    const p = points.map(([x, y]) => {
      switch (i) {
        case 0: return [width + x, y];
        case 1: return [width - y, height + x];
        case 2: return [-x, height - y];
        default: return [y, -x];
      }
    });
    commands.push(i ? 'L' : 'M', p[0], 'C', p[1], p[2], p[3]);
    if (hasArc) commands.push('A', radius, radius, 0, 0, 1, p[4]);
    commands.push('C', p[5], p[6], p[7]);
  }
  return commands.join(' ') + ' Z';
}

// Attach to borderless, equal-corner elements. Keep clipping on a paint layer.
export function observeCorners(nodes) {
  const elements = Array.from(nodes);
  function clear(el) {
    el.removeAttribute('data-g2');
    el.style.removeProperty('--g2-path');
  }
  const observer = new ResizeObserver(entries => {
    for (const {target} of entries) refresh(target);
  });
  function refresh(el) {
    const style = getComputedStyle(el);
    const size = el.getBoundingClientRect();
    const path = continuousRect(size.width, size.height, parseFloat(style.borderTopLeftRadius));
    const value = `path("${path}")`;
    if (!path || !CSS.supports('clip-path', value)) return clear(el);
    el.style.setProperty('--g2-path', value);
    el.setAttribute('data-g2', '');
  }
  for (const el of elements) observer.observe(el, { box: 'border-box' });
  function dispose() {
    observer.disconnect();
    elements.forEach(clear);
  }
  dispose.refresh = () => elements.forEach(refresh);
  dispose.refresh();
  return dispose;
}
