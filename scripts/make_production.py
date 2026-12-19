"""Build the launch copy of the site for www.mega.tc.

Usage (from the repository folder):  python scripts/make_production.py
Writes a ready-to-upload copy into ./production/ (the preview site is not changed):
  * /NEWMEGA/ paths become / and preview URLs become https://www.mega.tc/
  * the preview "noindex" tags are removed (admin and 404 keep noindex)
  * sitemap.xml, robots.txt and .htaccess (GoDaddy / Apache: HTTPS + www redirect, caching,
    compression, 404 page) are added
  * preview-only files (admin, CMS config, unused videos) are left out
"""
import re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'production'
SITE = 'https://www.mega.tc/'
SKIP = {'.git', '.github', 'production', 'scripts', 'content', 'i18n', 'admin', '__pycache__'}
SKIP_FILES = {'sitemap-preview.xml', '.pages.yml', '.nojekyll', '.gitignore', 'CNAME', 'hero-video.mp4', 'hero-video-mobile.mp4'}
KEEP_NOINDEX = {'admin', '404.html', 'bio-cng-biogas-plant-epc-mega-engineering'}  # hidden pages stay out of Google
TEXT = {'.html', '.css', '.js', '.json', '.xml', '.txt', '.webmanifest', '.svg'}

HTACCESS = r"""# MEGA Engineering - www.mega.tc (static site on Apache / GoDaddy cPanel)
Options -Indexes
DirectoryIndex index.html
ErrorDocument 404 /404.html

<IfModule mod_rewrite.c>
RewriteEngine On
# mega.tc -> https://www.mega.tc (one address for Google)
RewriteCond %{HTTP_HOST} ^mega\.tc$ [NC]
RewriteRule ^(.*)$ https://www.mega.tc/$1 [L,R=301]
RewriteCond %{HTTP_HOST} ^www\.mega\.tc$ [NC]
RewriteCond %{HTTPS} off
RewriteCond %{HTTP:X-Forwarded-Proto} !https
RewriteRule ^(.*)$ https://www.mega.tc/$1 [L,R=301]
# old WordPress addresses
RewriteRule ^blog/?$ /our-blogs-2/ [L,R=301]
RewriteRule ^feed/?$ /our-blogs-2/ [L,R=301]
RewriteRule ^comments/feed/?$ /our-blogs-2/ [L,R=301]
RewriteRule ^(wp-admin|wp-login\.php)(/.*)?$ / [L,R=301]
RewriteRule ^beet-molasses-bioethanol/?$ /our-blogs-2/ [L,R=302]
</IfModule>

# never serve hidden files (deploy state, config) or source folders
<IfModule mod_rewrite.c>
RewriteRule (^|/)\.(?!well-known/) - [F,L]
</IfModule>
<FilesMatch "(^\.|\.(bak|config|sql|log|sh|py|yml|yaml|md)$)">
Require all denied
</FilesMatch>

<IfModule mod_headers.c>
Header always set Strict-Transport-Security "max-age=31536000" env=HTTPS
Header always set Permissions-Policy "camera=(), microphone=(), geolocation=(), payment=()"
Header always set X-Content-Type-Options "nosniff"
Header always set Referrer-Policy "strict-origin-when-cross-origin"
Header always set X-Frame-Options "SAMEORIGIN"
<FilesMatch "\.(html)$">
Header set Cache-Control "no-cache"
</FilesMatch>
<FilesMatch "\.(css|js|jpg|jpeg|png|webp|gif|svg|ico|mp4|woff2?)$">
Header set Cache-Control "public, max-age=31536000"
</FilesMatch>
<FilesMatch "\.(pdf)$">
Header set Cache-Control "public, max-age=2592000"
</FilesMatch>
</IfModule>

<IfModule mod_deflate.c>
AddOutputFilterByType DEFLATE text/html text/css text/plain text/xml application/javascript application/json application/xml image/svg+xml
</IfModule>

AddType video/mp4 .mp4
AddType image/webp .webp
"""

def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    for src in ROOT.rglob('*'):
        rel = src.relative_to(ROOT)
        if rel.parts[0] in SKIP or '__pycache__' in rel.parts or src.is_dir() or rel.name in SKIP_FILES or rel.name.startswith('missing-'):
            continue
        dst = OUT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix.lower() not in TEXT:
            shutil.copy2(src, dst)
            continue
        t = src.read_text(encoding='utf-8')
        t = t.replace('https://mega-engineering.github.io/NEWMEGA/', SITE).replace('/NEWMEGA/', '/')
        if src.suffix == '.html' and not (set(rel.parts) & KEEP_NOINDEX) and 'class="mx-langnote"' not in t:
            # language copies whose text is still English keep noindex (no duplicate content)
            t = re.sub(r'<meta[^>]*name="robots"[^>]*>\s*|<meta[^>]*content="noindex[^"]*"[^>]*name="robots"[^>]*>\s*', '', t)
        dst.write_text(t, encoding='utf-8')
    sm = (ROOT / 'sitemap-production.xml').read_text(encoding='utf-8')
    (OUT / 'sitemap.xml').write_text(sm, encoding='utf-8')
    (OUT / 'robots.txt').write_text(
        'User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: ' + SITE + 'sitemap.xml\n', encoding='utf-8')
    (OUT / '.htaccess').write_text(HTACCESS, encoding='utf-8')
    left = [p for p in OUT.rglob('*.html') if '/NEWMEGA/' in p.read_text(encoding='utf-8')]
    print('Production copy written to', OUT, '| pages still mentioning /NEWMEGA/:', len(left))

if __name__ == '__main__':
    main()
