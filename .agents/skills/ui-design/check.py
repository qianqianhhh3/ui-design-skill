"""Render a URL or the bundled demo and save visual review artifacts."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright, Error

HERE = Path(__file__).resolve().parent
SIZES = {1440: (960, "desktop"), 768: (1024, "tablet"), 390: (844, "mobile"),
         320: (720, None), 639: (900, None), 640: (900, None),
         1023: (900, None), 1024: (900, None)}

GEOMETRY = """() => {
  const errors = [];
  const width = document.documentElement.clientWidth;
  if (document.documentElement.scrollWidth > width + 1) errors.push('page overflow');
  for (const el of document.querySelectorAll('body *')) {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height || getComputedStyle(el).visibility === 'hidden') continue;
    const desc = el.tagName + '#' + el.id + ' ' + (el.innerText || '').slice(0, 32);
    if (r.left < -1 || r.right > width + 1) errors.push('outside viewport ' + desc);
    if (el.clientWidth && el.scrollWidth > el.clientWidth + 1 &&
        !['auto','scroll'].includes(getComputedStyle(el).overflowX))
      errors.push('horizontal overflow ' + desc);
    if (el.clientHeight && el.scrollHeight > el.clientHeight + 1 &&
        ['hidden','clip'].includes(getComputedStyle(el).overflowY))
      errors.push('vertical clipping ' + desc);
  }
  return errors;
}"""


def test_example(page, width, errors, out, name):
    def check(ok, message):
        if not ok:
            errors.append(message)

    def boxes(css):
        return page.locator(css).evaluate_all('els => els.map(e => e.getBoundingClientRect().toJSON())')

    def capture(state):
        errors.extend(page.evaluate(GEOMETRY))
        if name:
            page.screenshot(path=out / f'{name}-{state}.png', full_page=True, animations='disabled')

    main, aside = boxes('section, aside')
    check(aside['top'] >= main['bottom'] if width < 640 else
          aside['top'] == main['top'] and aside['left'] >= main['right'], 'pane alignment')
    for selector in ['.slot', '.text', '.tick']:
        check(len({b['left'] for b in boxes(selector)}) == 1, selector + ' alignment')
    for rect in boxes('button, summary'):
        check(min(rect['width'], rect['height']) >= 48, 'small hit area')
    check(page.locator('.list button').nth(1).evaluate("""el =>
        Math.abs(parseFloat(getComputedStyle(el,'::before').left) -
        el.querySelector('.text').offsetLeft) < 1"""), 'separator alignment')

    timer = page.locator('#timer')
    face = page.locator('polygon')
    initial = face.get_attribute('points')
    # Clicking a task may scroll the page. Compare document coordinates.
    def timer_bounds():
        return timer.evaluate('''el => {
            const r = el.getBoundingClientRect();
            return [r.left + scrollX, r.top + scrollY, r.width, r.height];
        }''')

    bounds = timer_bounds()
    page.keyboard.press('Tab')
    check(timer.evaluate("el => el.matches(':focus-visible') && getComputedStyle(el).outlineStyle !== 'none'"),
          'missing keyboard focus')
    page.locator('.list button').nth(1).click()
    check(page.locator('#task').inner_text() == '绘制首页草图', 'task selection')
    before = boxes('.options button')
    option = page.locator('[data-min="15"]')
    option.hover()
    page.mouse.down()
    page.wait_for_timeout(180)
    check(before == boxes('.options button'), 'pressed group shifted')
    check(option.evaluate("el => getComputedStyle(el).borderTopLeftRadius") == '14px', 'pressed shape')
    page.mouse.up()
    page.wait_for_timeout(180)
    check(before == boxes('.options button'), 'selected group shifted')
    check(page.locator('.options [aria-pressed=true]').count() == 1 and
          page.locator('#digits').inner_text() == '15:00', 'duration selection')
    timer.click()
    page.mouse.move(0, 0)
    page.wait_for_timeout(400)
    check(face.get_attribute('points') != initial and timer_bounds() == bounds, 'unstable shape morph')
    check(option.is_disabled() and timer.get_attribute('aria-label') == '暂停专注', 'running state')
    capture('running')
    page.set_viewport_size(dict(width=768 if width < 640 else 390, height=844))
    check(page.locator('#task').inner_text() == '绘制首页草图' and
          timer.get_attribute('aria-label') == '暂停专注', 'resize lost state')
    page.set_viewport_size(dict(width=width, height=SIZES[width][0]))
    page.wait_for_function("document.querySelector('#digits').textContent !== '15:00'")
    timer.press('Space')
    check(timer.get_attribute('aria-label') == '继续专注', 'keyboard pause')
    page.emulate_media(reduced_motion='reduce')
    timer.click()
    timer.click()
    check(face.get_attribute('points') == initial, 'reduced motion')
    page.locator('#reset').click()
    check(page.locator('#digits').inner_text() == '15:00' and option.is_enabled(), 'reset')
    page.locator('summary').click()
    check(page.locator('details p').is_visible(), 'disclosure')
    page.evaluate("""() => {
        document.querySelector('.text b').textContent = '这是一个需要自动换行的长任务标题';
        document.documentElement.style.fontSize = '125%';
    }""")
    errors.extend(page.evaluate(GEOMETRY))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url', nargs='?')
    parser.add_argument('--out', type=Path, default=Path('review'))
    parser.add_argument('--ready', default='body')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    url = args.url
    if not url:
        class Handler(SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(HERE.parents[2])))
        Thread(target=server.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/example/'
    report = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        for width, (height, name) in SIZES.items():
            errors = []
            report[width] = errors
            page = browser.new_page(viewport=dict(width=width, height=height))
            page.set_default_timeout(5000)
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)
            try:
                response = page.goto(url, timeout=30000)
                if response and not response.ok:
                    errors.append(f'HTTP {response.status}')
                page.locator(args.ready).first.wait_for(state='visible')
                page.evaluate('document.fonts.ready')
                errors.extend(page.evaluate(GEOMETRY))
                if name or errors:
                    page.screenshot(path=args.out / f'{name or width}.png', full_page=True,
                                    animations='disabled')
                if not args.url:
                    test_example(page, width, errors, args.out, name)
            except Error as exc:
                errors.append(str(exc))
            finally:
                page.close()
            print(width, errors or 'PASS', flush=True)
        browser.close()
    if not args.url:
        server.shutdown()
        server.server_close()
    (args.out / 'report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False))
    raise SystemExit(int(any(report.values())))


if __name__ == '__main__':
    main()
