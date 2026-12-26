const groups = {
  品牌色: {brand: '品牌主色', hover: '悬停', accent: '强调', tint: '浅底'},
  状态色: {success: '成功', warning: '警告', danger: '错误', info: '信息'},
  中性色: {ink: '主要文字', muted: '次要文字', subtle: '次级图标', outline: '浅描边',
    line: '分隔线', panel: '分区', canvas: '画布', surface: '表面'}
};
const palette = document.querySelector('#palette');
const search = document.querySelector('input');
const notice = document.querySelector('output');
const styles = getComputedStyle(document.documentElement);
let timer;

async function copy(value) {
  try {
    await navigator.clipboard.writeText(value);
    notice.textContent = '已复制 ' + value;
    clearTimeout(timer);
    timer = setTimeout(() => notice.textContent = '', 1800);
  } catch {
    window.prompt('请手动复制 CSS 引用', value);
  }
}

function render() {
  palette.replaceChildren();
  const query = search.value.trim().toLowerCase();
  for (const [name, colors] of Object.entries(groups)) {
    const section = document.createElement('section');
    section.innerHTML = '<h2></h2><div class="grid"></div>';
    section.firstChild.textContent = name;
    const grid = section.lastChild;
    for (const [token, label] of Object.entries(colors)) {
      const key = '--' + token;
      const hex = styles.getPropertyValue(key).trim();
      if (![name, label, key, hex].some(s => s.toLowerCase().includes(query))) continue;
      const card = document.querySelector('template').content.firstElementChild.cloneNode(true);
      card.querySelector('.sample').style.backgroundColor = 'var(' + key + ')';
      card.querySelector('b').textContent = label;
      card.querySelector('code').textContent = key;
      card.querySelector('small').textContent = hex;
      card.onclick = () => copy('var(' + key + ')');
      grid.append(card);
    }
    if (grid.childElementCount) palette.append(section);
  }
  document.querySelector('#empty').hidden = !!palette.childElementCount;
}
search.addEventListener('input', render);
render();
