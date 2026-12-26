"""Run the timer demo through the reusable Skill checker."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.agents/skills/ui-design'))
from check import GEOMETRY, SIZES, run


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
    def outline():
        return page.locator('section').evaluate("el => getComputedStyle(el, '::before').clipPath")

    check(page.locator('[data-g2]').count() == 7 and outline().startswith('path('), 'G2 missing')
    original = outline()
    compare = page.locator('#compare')
    compare.click()
    capture('corners')
    panes = boxes('section, aside')
    page.locator('[data-profile=g1]').click()
    check(outline() == 'none', 'G1 fallback')
    check(panes == boxes('section, aside'), 'corner switch moved panels')
    page.locator('[data-profile=g2]').click()
    check(outline() == original, 'G2 restore')
    for rect in boxes('button, summary'):
        check(min(rect['width'], rect['height']) >= 48, 'small hit area')
    check(page.locator('.list button').nth(1).evaluate("""el =>
        Math.abs(parseFloat(getComputedStyle(el,'::before').left) -
        el.querySelector('.text').offsetLeft) < 1"""), 'separator alignment')

    compare.click()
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
    page.wait_for_function('''old => {
        const value = getComputedStyle(document.querySelector('section'), '::before').clipPath;
        return value.startsWith('path(') && value !== old;
    }''', arg=original)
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


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(f'http://127.0.0.1:{server.server_port}/example/', ROOT / 'review',
                ready='#timer', exercise=test_example)
        finally:
            server.shutdown()
