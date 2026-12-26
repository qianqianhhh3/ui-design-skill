const $ = selector => document.querySelector(selector);
const tasks = [
  ['整理调研笔记', '学习', 'M5 3h14v18H5z M9 8h6 M9 12h6 M9 16h3'],
  ['绘制首页草图', '设计', 'M4 20l5-1L21 7l-4-4L5 15z M14 6l4 4'],
  ['阅读《小王子》', '阅读', 'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14'],
  ['练习英语听力', '语言', 'M3 16v-4a9 9 0 0 1 18 0v4 M3 14h4v6H5q-2 0-2-2z M21 14h-4v6h2q2 0 2-2z'],
  ['安排明日计划', '日程', 'M3 5h18v16H3z M7 3v4 M17 3v4 M3 10h18 M7 15h4']
];
const timer = $('#timer');
const reset = $('#reset');
const choices = $('.options');
const list = $('.list');
let duration = 25 * 60000;
let remaining = duration;
let deadline = 0;
let interval;

function select(group, current) {
  for (const item of group.children) item.setAttribute('aria-pressed', item === current);
}

tasks.forEach(([name, category, path], index) => {
  const row = document.createElement('button');
  row.innerHTML = `<span class="slot"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${path}"/></svg></span>
    <span class="text"><b>${name}</b><small>${category}</small></span><span class="tick" aria-hidden="true"></span>`;
  row.onclick = () => {
    select(list, row);
    $('#task').textContent = name;
  };
  list.append(row);
  if (!index) row.click();
});

// Both contours share radial samples. Only the polygon changes during a morph.
const styles = getComputedStyle(timer);
const lobes = Number(styles.getPropertyValue('--lobes'));
const samples = Array.from({length: 240}, (_, i) => {
  const angle = i * Math.PI / 120;
  const x = Math.cos(angle), y = Math.sin(angle);
  const flower = 92 + 7 * Math.cos(lobes * angle);
  const square = 89 / Math.pow(x ** 4 + y ** 4, .25);
  return {x, y, flower, square};
});
let progress = 0, frame;
function morph(target) {
  cancelAnimationFrame(frame);
  const start = performance.now();
  const from = progress;
  const ms = parseFloat(styles.getPropertyValue('--morph'));
  function draw(now) {
    const t = !ms || from === target ? 1 : Math.min(1, Math.max(0, (now - start) / ms));
    progress = from + (target - from) * (1 - (1 - t) ** 3);
    $('polygon').setAttribute('points', samples.map(({x, y, flower, square}) => {
      const radius = flower + progress * (square - flower);
      return [x * radius, y * radius].join(',');
    }).join(' '));
    if (t < 1) frame = requestAnimationFrame(draw);
  }
  draw(start);
}

function display() {
  const seconds = Math.ceil(remaining / 1000);
  $('#digits').textContent = [Math.floor(seconds / 60), seconds % 60]
    .map(value => String(value).padStart(2, '0')).join(':');
}

function update() {
  const running = deadline > 0;
  const locked = running || (remaining > 0 && remaining < duration);
  const verb = running ? '暂停专注' : locked ? '继续专注' : '开始专注';
  $('#verb').textContent = verb;
  timer.setAttribute('aria-label', verb);
  $('.action path').setAttribute('d', running ? 'M4 2h4v16H4z M12 2h4v16h-4z' : 'M4 2L18 10L4 18Z');
  $('#status').textContent = running ? '专注中' : locked ? '已暂停' : remaining ? '准备专注' : '本轮完成';
  reset.disabled = !locked && !!remaining;
  for (const button of [...choices.children, ...list.children]) button.disabled = locked;
  display();
  morph(Number(running));
}

function tick() {
  remaining = Math.max(0, deadline - Date.now());
  if (remaining) return display();
  clearInterval(interval);
  deadline = 0;
  update();
}

timer.onclick = () => {
  if (deadline) {
    remaining = Math.max(0, deadline - Date.now());
    clearInterval(interval);
    deadline = 0;
  } else {
    deadline = Date.now() + (remaining || duration);
    remaining = remaining || duration;
    interval = setInterval(tick, 250);
  }
  update();
};

reset.onclick = () => {
  clearInterval(interval);
  deadline = 0;
  remaining = duration;
  update();
  timer.focus();
};
for (const option of choices.children) {
  option.onclick = () => {
    duration = remaining = Number(option.dataset.min) * 60000;
    select(choices, option);
    update();
  };
}
update();
