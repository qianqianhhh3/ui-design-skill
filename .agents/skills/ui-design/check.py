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


def test_example(page, width, errors):
    cards = page.locator('button')
    boxes = cards.evaluate_all('els => els.map(e => e.getBoundingClientRect().toJSON())')
    columns = 4 if width >= 640 else 2
    if len(boxes) != 16 or sum(b['top'] == boxes[0]['top'] for b in boxes) != columns:
        errors.append('unexpected card count or column count')
    for i, box in enumerate(boxes):
        if min(box['height'], box['width']) < 44:
            errors.append('small target')
        for other in boxes[:i]:
            if (box['left'] < other['right'] and other['left'] < box['right']
                    and box['top'] < other['bottom'] and other['top'] < box['bottom']):
                errors.append('overlapping cards')
    search = page.get_by_role('searchbox')
    search.focus()
    page.keyboard.press('Tab')
    if not cards.first.evaluate("el => el.matches(':focus-visible') && getComputedStyle(el).outlineStyle !== 'none'"):
        errors.append('missing keyboard focus')
    search.fill('无匹配')
    if not page.locator('#empty').is_visible():
        errors.append('empty state missing')
    search.fill('#3455db')
    if cards.count() != 1 or cards.first.locator('code').inner_text() != '--brand':
        errors.append('search mismatch')
    cards.first.click()
    page.wait_for_function("document.querySelector('output').textContent.includes('var(--brand)')")
    if page.evaluate("navigator.clipboard.readText()") != 'var(--brand)':
        errors.append('clipboard mismatch')
    with page.expect_download() as download:
        page.get_by_role('link').click()
    if download.value.path().read_bytes() != (HERE / 'tokens.css').read_bytes():
        errors.append('download mismatch')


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
            page = browser.new_page(viewport=dict(width=width, height=height),
                                    permissions=[] if args.url else ['clipboard-write', 'clipboard-read'])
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
                    test_example(page, width, errors)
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
