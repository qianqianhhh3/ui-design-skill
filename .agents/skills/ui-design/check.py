"""Render a URL and save visual review artifacts."""
import argparse
import json
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright, Error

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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url')
    parser.add_argument('--out', type=Path, default=Path('review'))
    parser.add_argument('--ready', default='body')
    args = parser.parse_args()
    run(args.url, args.out, args.ready)


def run(url, out, ready='body', exercise=None):
    out.mkdir(parents=True, exist_ok=True)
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
                page.locator(ready).first.wait_for(state='visible')
                page.evaluate('document.fonts.ready')
                errors.extend(page.evaluate(GEOMETRY))
                if name or errors:
                    page.screenshot(path=out / f'{name or width}.png', full_page=True,
                                    animations='disabled')
                if exercise:
                    exercise(page, width, errors, out, name)
            except Error as exc:
                errors.append(str(exc))
            finally:
                page.close()
            print(width, errors or 'PASS', flush=True)
        browser.close()
    (out / 'report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False))
    raise SystemExit(int(any(report.values())))


if __name__ == '__main__':
    main()
