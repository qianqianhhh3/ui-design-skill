import { cornerProfile, observeCorners } from '../.agents/skills/ui-design/assets/continuous-corners.mjs';

const panels = document.querySelectorAll('section, aside, .slot');
const compare = document.querySelector('#compare');
const profiles = document.querySelector('#profiles');
const choices = profiles.querySelectorAll('button');
const corners = observeCorners(panels);
window.addEventListener('resize', corners.refresh);
// Show just the upper left corner, with its straight-to-curve join marked.
const { points, radius } = cornerProfile(220, 220, 42);
const [a, b, c, d, e, f, g, h] = points.map(([x, y]) => [y, -x]);
document.querySelector('#zoom').setAttribute('d',
  `M0 76L${a}C${b} ${c} ${d}A${radius} ${radius} 0 0 1 ${e}C${f} ${g} ${h}H120V76Z`);
document.querySelector('#join').setAttribute('cx', h[0]);

compare.onclick = () => {
  profiles.hidden = !profiles.hidden;
  compare.setAttribute('aria-expanded', String(!profiles.hidden));
};
for (const choice of choices) {
  choice.onclick = () => {
    document.body.classList.toggle('circular', choice.dataset.profile === 'g1');
    for (const button of choices) button.setAttribute('aria-pressed', button === choice);
  };
}
