"""Builds the Hostinger upload package.  Run:  python tools/package.py
Output (git-ignored):  deploy/public_html/  (upload its CONTENTS to public_html)  and  deploy/atsolvochem-hostinger.zip
Only the live site is packaged: no tools, notes, old backups, logs or cPanel leftovers."""
import os, re, shutil, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(HERE)
OUT = os.path.join(R, 'deploy'); PUB = os.path.join(OUT, 'public_html'); ZIP = os.path.join(OUT, 'atsolvochem-hostinger.zip')

# regenerate pages so the package never ships stale HTML
subprocess.run([sys.executable, os.path.join(HERE, 'build.py')], check=True, stdout=subprocess.DEVNULL)

HTACCESS = """# A T Solvochem - Hostinger (LiteSpeed/Apache). Choose the PHP version in hPanel > Advanced > PHP Configuration.
Options -Indexes
DirectoryIndex index.html
ErrorDocument 404 /404.html

# send everything to https (free SSL is enabled in hPanel > Security > SSL)
RewriteEngine On
RewriteCond %{HTTPS} !=on
RewriteCond %{HTTP:X-Forwarded-Proto} !https
RewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]

<IfModule mod_deflate.c>
  AddOutputFilterByType DEFLATE text/html text/css application/javascript image/svg+xml application/xml
</IfModule>
<IfModule mod_expires.c>
  ExpiresActive On
  ExpiresByType image/webp "access plus 1 year"
  ExpiresByType image/jpeg "access plus 1 year"
  ExpiresByType image/png "access plus 1 year"
  ExpiresByType image/svg+xml "access plus 1 year"
  ExpiresByType text/css "access plus 1 week"
  ExpiresByType application/javascript "access plus 1 week"
</IfModule>
<IfModule mod_headers.c>
  Header always set X-Content-Type-Options "nosniff"
  Header always set Referrer-Policy "strict-origin-when-cross-origin"
</IfModule>

# keep notes and source files private
<FilesMatch "\\.(md|py|json|log)$">
  Require all denied
</FilesMatch>
"""

top_files = [f for f in os.listdir(R) if f.endswith('.html')] + ['email1.php', 'robots.txt', 'sitemap.xml']
folders = ['css', 'js', 'images']

if os.path.isdir(OUT):
    shutil.rmtree(OUT, ignore_errors=True)   # OneDrive can lock folders; leftovers are overwritten below
    if os.path.isdir(PUB):
        print('note: old deploy folder not fully removed (locked) - delete deploy/ manually if stale files matter')
os.makedirs(PUB, exist_ok=True)
for f in top_files:
    shutil.copy2(os.path.join(R, f), os.path.join(PUB, f))
for d in folders:
    shutil.copytree(os.path.join(R, d), os.path.join(PUB, d), ignore=shutil.ignore_patterns('Thumbs.db', '*.map'), dirs_exist_ok=True)
open(os.path.join(PUB, '.htaccess'), 'w', encoding='utf-8', newline='\n').write(HTACCESS)

# every local file referenced by the pages must be in the package
missing = set()
for f in [x for x in os.listdir(PUB) if x.endswith('.html')]:
    src = open(os.path.join(PUB, f), encoding='utf-8').read()
    for ref in re.findall(r'(?:href|src|action|data-full)="([^"#?]+)', src):
        if re.match(r'(https?:|mailto:|tel:|data:|//)', ref):
            continue
        if not os.path.exists(os.path.join(PUB, ref.lstrip('/'))):
            missing.add(f'{f} -> {ref}')
if missing:
    print('MISSING FILES:'); [print('  ' + m) for m in sorted(missing)]; sys.exit(1)

with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
    for root, _d, files in os.walk(PUB):
        for fn in files:
            p = os.path.join(root, fn); z.write(p, os.path.relpath(p, PUB).replace(os.sep, '/'))

n = sum(len(fs) for _r, _d, fs in os.walk(PUB))
print(f'OK: {n} files -> {PUB}\n    zip {os.path.getsize(ZIP) / 1048576:.1f} MB -> {ZIP}')
