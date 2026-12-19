"""Daily health check for the live MEGA website.

Opens every page in the sitemap and every image, file, style and script those pages use on the
same site, and reports anything that does not load. If a problem is found the script ends with an
error, so GitHub marks the run as failed and e-mails the repository owner with the list.

Usage:  python scripts/health_check.py [site-url]
        default site: $SITE_URL or https://www.mega.tc/
"""
import concurrent.futures as cf
import html
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

SITE = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get('SITE_URL') or 'https://www.mega.tc/').rstrip('/') + '/'
PREVIEW = 'github.io' in SITE
SITEMAP = SITE + ('sitemap-preview.xml' if PREVIEW else 'sitemap.xml')
HOST = urllib.parse.urlparse(SITE).netloc
UA = {'User-Agent': 'MEGA-site-health-check/1.0 (+https://github.com/Mega-Engineering/NEWMEGA)'}


def fetch(url, method='GET', tries=3):
    """Return (status, body-or-None, final-url). Retries short network hiccups."""
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA, method=method)
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read() if method == 'GET' else None
                return r.status, body, r.geturl()
        except urllib.error.HTTPError as e:
            if e.code in (405, 501) and method == 'HEAD':
                return fetch(url, 'GET', 1)
            if e.code < 500:
                return e.code, None, url
            last = (e.code, None, url)
        except Exception as e:  # timeout, DNS, TLS
            last = (0, str(e)[:80], url)
        time.sleep(2 * (i + 1))
    return last


def main():
    problems = []
    status, body, _ = fetch(SITEMAP)
    if status != 200 or not body:
        print(f'::error::Sitemap could not be opened: {SITEMAP} (status {status})')
        sys.exit(1)
    pages = sorted(set(re.findall(r'<loc>([^<]+)</loc>', body.decode('utf-8', 'replace'))))
    if PREVIEW:
        pass
    elif not pages or not pages[0].startswith(SITE):
        pages = [SITE + p.split('/', 3)[-1] if p.startswith('http') else p for p in pages]
    print(f'Checking {len(pages)} pages on {SITE}')

    assets = set()

    def check_page(url):
        st, b, final = fetch(url)
        if st != 200 or b is None:
            return url, f'page does not open (status {st})', set()
        t = b.decode('utf-8', 'replace')
        found = set()
        for ref in re.findall(r'(?:href|src)="([^"#]+)"', t) + [s.strip().split(' ')[0] for v in re.findall(r'srcset="([^"]+)"', t) for s in v.split(',')]:
            ref = html.unescape(ref)
            full = urllib.parse.urljoin(final, ref)
            p = urllib.parse.urlparse(full)
            if p.scheme in ('http', 'https') and p.netloc == HOST:
                found.add(full.split('#')[0])
        missing = []
        if 'mx-wa-link' not in t and '/our-blogs-2/' not in url and 'gobardhan' not in url:
            missing.append('WhatsApp link missing')
        if '<title>' not in t:
            missing.append('page title missing')
        return url, '; '.join(missing), found

    with cf.ThreadPoolExecutor(8) as ex:
        for url, msg, found in ex.map(check_page, pages):
            if msg:
                problems.append(f'{url}: {msg}')
            assets |= found

    assets -= set(pages)
    print(f'Checking {len(assets)} linked files and pages')

    def check_asset(url):
        st, _, _ = fetch(url, 'HEAD')
        return url, st

    with cf.ThreadPoolExecutor(8) as ex:
        for url, st in ex.map(check_asset, sorted(assets)):
            if st != 200:
                problems.append(f'{url}: does not load (status {st})')

    # contact form and redirects
    st, b, _ = fetch(SITE + 'contact-mega-engineering-epc-company/')
    if st == 200 and b and b'class="lead mx-form"' not in b:
        problems.append('Contact page: enquiry form missing')
    if not PREVIEW and HOST == 'www.mega.tc':
        st, _, final = fetch('http://mega.tc/', 'GET')
        if not final.startswith('https://www.mega.tc/'):
            problems.append(f'http://mega.tc/ does not forward to https://www.mega.tc/ (ends at {final})')

    if problems:
        print(f'::error::{len(problems)} problem(s) found on {SITE}')
        for p in problems[:200]:
            print('::error::' + p)
        sys.exit(1)
    print(f'All good: {len(pages)} pages and {len(assets)} files load correctly.')


if __name__ == '__main__':
    main()
