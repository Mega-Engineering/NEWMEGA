#!/usr/bin/env python3
# Build new blog articles into static SEO-friendly pages.
from pathlib import Path
import os,re,html,json,datetime,shutil
from urllib.parse import urlparse
import yaml,mistune
MD=mistune.create_markdown(escape=False,plugins=['table','strikethrough','url','footnotes','task_lists'])
ROOT=Path(__file__).resolve().parents[1]
BASE=os.environ.get('MEGA_BASE','/NEWMEGA/').rstrip('/')+'/'
PROD=os.environ.get('MEGA_PRODUCTION','0')=='1'
CANON='https://www.mega.tc/'
try: legacy=json.loads((ROOT/'content/legacy-posts.json').read_text())
except:legacy=[]

def clean(s):return html.escape(str(s or ''),quote=True)
def slugify(s):return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
def imgsrc(path):
 p=str(path or '').strip()
 if not p:return ''
 if p.startswith('/NEWMEGA/') or p.startswith('http://') or p.startswith('https://'):return p
 if p.startswith('/'):return BASE+p.lstrip('/')
 return BASE+p

def read_posts():
 posts=[]
 for path in sorted(list((ROOT/'content/posts').glob('*.md'))+list((ROOT/'content/special').glob('*.md'))):
  raw=path.read_text(encoding='utf-8')
  mt=re.match(r'\A---\s*\n(.*?)\n---\s*\n(.*)',raw,re.S)
  if not mt:
   print('::warning::Skipped',path.name,'- the article settings block is missing');continue
  try:data=yaml.safe_load(mt.group(1)) or {}
  except Exception as e:
   print('::warning::Skipped',path.name,'- the article settings could not be read:',str(e)[:120]);continue
  if not isinstance(data,dict):
   print('::warning::Skipped',path.name,'- the article settings are not valid');continue
  if data.get('published') not in [True,'true','True',1]:continue
  date=data.get('date') or datetime.date.today()
  date=date.isoformat() if hasattr(date,'isoformat') else str(date)
  slug=slugify(path.stem)
  if not slug or slug in {'blog','admin','about-us','our-blogs-2'}:continue
  desc=str(data.get('description') or '').strip()[:280]
  title=str(data.get('title') or '').strip()
  if not title or not desc:
   print('::warning::Skipped',path.name,'- an article needs a title and a short summary');continue
  posts.append(dict(slug=slug,title=title,date=date,author=str(data.get('author') or 'MEGA Engineering Team'),category=str(data.get('category') or 'Engineering Insights'),description=desc,cover=imgsrc(data.get('cover')),body=mt.group(2),content_format=str(data.get('content_format') or 'markdown'),legacy=False))
 return sorted(posts,key=lambda x:x['date'],reverse=True)

def global_header():
 return f'<div class="stripe"></div><header class="header"><div class="wrap head-inner"><a class="brand" href="{BASE}"><img src="{BASE}assets/mega-logo.png" alt="MEGA Engineering logo" width="170" height="49"></a><nav class="nav" aria-label="Main navigation"><a href="{BASE}">Home</a><a href="{BASE}about-us/">About</a><a href="{BASE}business-lines/">Business Lines</a><a href="{BASE}engineering-services/">Services</a><a href="{BASE}our-blogs-2/">Blogs</a><a href="{BASE}contact-mega-engineering-epc-company/">Contact</a></nav></div></header>'

def global_footer():
 return f'<footer class="footer"><div class="wrap"><p><strong>MEGA Engineering</strong> — Engineering, procurement and construction solutions.</p><p><a href="{BASE}about-us/">About</a> · <a href="{BASE}our-blogs-2/">Articles</a> · <a href="{BASE}contact-mega-engineering-epc-company/">Contact</a></p></div></footer>'

def document(title,desc,url,body,schema=None,image=''):
 robots='<meta name="robots" content="index,follow">' if PROD else '<meta name="robots" content="noindex,follow">'
 data=f'<script type="application/ld+json">{json.dumps(schema,ensure_ascii=False).replace("</","<\\/")}</script>' if schema else ''
 ogimage=f'<meta property="og:image" content="{clean(image)}">' if image else ''
 return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{clean(title)}</title><meta name="description" content="{clean(desc)}"><link rel="canonical" href="{clean(url)}">{robots}<meta property="og:type" content="article"><meta property="og:title" content="{clean(title)}"><meta property="og:description" content="{clean(desc)}"><meta property="og:url" content="{clean(url)}">{ogimage}<meta name="twitter:card" content="summary_large_image"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Barlow:wght@500;600;700&family=Source+Sans+3:wght@400;600;700&display=optional" rel="stylesheet"><link rel="stylesheet" href="{BASE}assets/site.css"><link rel="stylesheet" href="{BASE}assets/mega-editorial.css">{data}</head><body>{global_header()}{body}{global_footer()}<script defer src="{BASE}assets/mega-editorial.js"></script></body></html>'''

def card(p,i):
 name=clean(p['title']);desc=clean(p.get('description','')[:150]);category=clean(p.get('category') or 'Engineering Insights')
 img=p.get('cover') or f'{BASE}assets/design-image-0{(i%9)+1}.jpg'
 if img.endswith('.gif') and (ROOT/img.replace(BASE,'',1).replace('.gif','-poster.jpg')).exists(): img=img.replace('.gif','-poster.jpg')
 return f'''<article class="editorial-card reveal" data-blog-card data-category="{category}"><a href="{BASE}{clean(p['slug'])}/"><img class="editorial-image" loading="lazy" decoding="async" src="{clean(img)}" alt="{name}" onerror="this.src='{BASE}assets/hero-1.jpg'"></a><div class="editorial-body"><div class="editorial-meta"><span class="category-pill">{category}</span>{clean(p.get('date') or '')}</div><h3><a href="{BASE}{clean(p['slug'])}/">{name}</a></h3><p>{desc}</p><a class="view-link" href="{BASE}{clean(p['slug'])}/">Read article →</a></div></article>'''

def build():
 posts=read_posts(); used={p['slug'] for p in posts}
 # keep old WordPress article paths; dynamically created posts can never overwrite existing original pages
 posts=[p for p in posts if p.get('content_format')=='standalone-html' or not (ROOT/p['slug']/'index.html').exists() or 'class="article-shell"' in (ROOT/p['slug']/'index.html').read_text(encoding='utf-8',errors='ignore')]
 allcards=posts+[q for q in legacy if q['slug'] not in {x['slug'] for x in posts}]
 for p in posts:
  url=CANON+p['slug']+'/'
  if p.get('content_format')=='standalone-html':
   # Keep reviewed self-contained interactive HTML intact; include post in cards and sitemaps.
   if not (ROOT/p['slug']/'index.html').exists():
    raise FileNotFoundError('Standalone HTML missing for '+p['slug'])
   continue
  text=p['body'] if p.get('content_format')=='trusted-html' else MD(p['body'])
  toc=''
  if p.get('content_format')!='trusted-html':
   heads=[]
   def _h2(m):
    inner=m.group(1); hid=slugify(re.sub(r'<[^>]+>','',inner))[:60] or 'section'
    while hid in [x[0] for x in heads]: hid+='-x'
    heads.append((hid,re.sub(r'<[^>]+>','',inner))); return f'<h2 id="{hid}">{inner}</h2>'
   text=re.sub(r'<h2>(.*?)</h2>',_h2,text,flags=re.S)
   if len(heads)>=3:
    toc='<nav class="post-toc" aria-label="In this article"><strong>In this article</strong><ol>'+''.join(f'<li><a href="#{a}">{clean(b)}</a></li>' for a,b in heads)+'</ol></nav>'
   text=re.sub(r'<table>',r'<div class="post-table"><table>',text).replace('</table>','</table></div>')
  words=len(re.sub(r'<[^>]+>',' ',text).split()); mins=max(1,round(words/200))
  others=[q for q in allcards if q['slug']!=p['slug']]
  rel=[q for q in others if q.get('category')==p['category']][:3]
  rel+= [q for q in others if q not in rel][:3-len(rel)]
  related='<section class="post-related"><h2>Related articles</h2><div class="editorial-grid">'+''.join(card(q,i) for i,q in enumerate(rel))+'</div></section>' if rel else ''
  # images in rich text must remain relative to repo prefix
  text=re.sub(r'(src|href)=["\']/(?!NEWMEGA/|https?://)',lambda m:m.group(1)+'="'+BASE,text)
  img=f'<img class="article-hero" loading="eager" src="{clean(p["cover"])}" alt="{clean(p["title"])}">' if p['cover'] else ''
  schema={'@context':'https://schema.org','@type':'BlogPosting','headline':p['title'],'description':p['description'],'datePublished':p['date'],'author':{'@type':'Organization','name':p['author']},'publisher':{'@type':'Organization','name':'MEGA Engineering','url':CANON},'mainEntityOfPage':url}
  if p['cover']:schema['image']=p['cover'].replace('https://mega-engineering.github.io/NEWMEGA/',CANON)
  body=f'''<div class="progress-track"><div class="progress-value"></div></div><main class="article-shell"><a href="{BASE}our-blogs-2/">← Back to all articles</a><p class="kicker">{clean(p['category'])} · {clean(p['date'])}</p><h1>{clean(p['title'])}</h1><p class="article-lead">{clean(p['description'])}</p><p class="editorial-meta">Written by {clean(p['author'])} · {mins} min read</p>{img}{toc}<div class="body-copy">{text}</div><div class="share-row"><strong>Share this article</strong><a href="https://www.linkedin.com/sharing/share-offsite/?url={url}" target="_blank" rel="noopener">LinkedIn</a><button data-copy-link type="button">Copy link</button></div><div class="blog-cta"><h2>Discuss your next process plant project</h2><p>Talk with MEGA Engineering about your process, EPC and equipment requirements.</p><a href="{BASE}contact-mega-engineering-epc-company/">Contact our team →</a></div>{related}</main>'''
  target=ROOT/p['slug'];target.mkdir(exist_ok=True)
  (target/'index.html').write_text(document(p['title']+' | MEGA Engineering',p['description'],url,body,schema,p['cover']),encoding='utf-8')
 allposts=posts+[p for p in legacy if p['slug'] not in {x['slug'] for x in posts}]
 # Refresh the latest-insights cards on the homepage whenever new posts are published.
 home=ROOT/'index.html'
 if home.exists():
  h=home.read_text(encoding='utf-8')
  start=h.find('<section id="latest-insights"')
  if start>=0:
   a=h.find('<div class="editorial-grid">',start)
   b=h.find('</div><div class="stat-trio">',a)
   if a>=0 and b>a:
    newest=allposts[:3]
    blocks=''.join(card(p,i) for i,p in enumerate(newest))
    h=h[:a]+'<div class="editorial-grid">'+blocks+h[b:]
    home.write_text(h,encoding='utf-8')
 cats=[c for c in ['Ethanol & Distillery','Biogas & CBG','Industrial Technologies','Company Updates'] if c in {p.get('category') for p in allposts}]
 filters='<button class="filter-pill active" data-filter="All">All articles</button>'+''.join(f'<button class="filter-pill" data-filter="{clean(cat)}">{clean(cat)}</button>' for cat in cats)
 tiles=''.join(card(p,i) for i,p in enumerate(allposts))
 listing=f'''<main><section class="blog-list-banner"><div class="wrap"><p class="kicker">Engineering, Industry &amp; Company Updates</p><h1>Insights from MEGA Engineering</h1><p class="lede">Explore technical articles, industry developments, project highlights and company news from MEGA Engineering.</p><div class="blog-controls"><input id="blog-search" class="blog-search" type="search" aria-label="Search blog articles" placeholder="Search articles, topics, technology...">{filters}</div></div></section><section class="news-section"><div class="wrap"><div class="editorial-grid">{tiles}</div><p id="no-posts" class="empty-results" hidden>No articles match the selected category or search.</p></div></section></main>'''
 ls={'@context':'https://schema.org','@type':'CollectionPage','name':'MEGA Engineering Articles','url':CANON+'our-blogs-2/','mainEntity':{'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':i+1,'url':CANON+p['slug']+'/'} for i,p in enumerate(allposts)]}}
 content=document('Insights: Engineering, Industry & Company Updates | MEGA Engineering','Technical articles from MEGA Engineering on ethanol plants, biogas and CBG, CO₂ recovery, evaporation, ZLD and industrial EPC projects.',CANON+'our-blogs-2/',listing,ls)
 for key in ['our-blogs-2','blog']:
  path=ROOT/key;path.mkdir(exist_ok=True);(path/'index.html').write_text(content,encoding='utf-8')  # /blog/ is a copy; its canonical points to /our-blogs-2/
 # sitemap preview includes all original static paths + new articles
 allpages=[f'/{p.parent.relative_to(ROOT).as_posix()}/' if p.parent!=ROOT else '/' for p in ROOT.rglob('index.html') if not any(x in p.parts for x in ('.git','content','scripts','admin')) and p.parent.name!='blog' and 'http-equiv="refresh"' not in p.read_text(encoding='utf-8',errors='ignore')]
 allpages=sorted(set(allpages))
 sitemap=lambda base:'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{html.escape(base+slug.lstrip("/"))}</loc></url>\n' for slug in allpages)+'</urlset>\n'
 (ROOT/'sitemap-preview.xml').write_text(sitemap('https://mega-engineering.github.io/NEWMEGA/'),encoding='utf-8')
 (ROOT/'sitemap-production.xml').write_text(sitemap(CANON),encoding='utf-8')
 print('Published existing WordPress blogs:',len(legacy),'New published CMS posts:',len(posts),'Total article cards:',len(allposts),'Static pages:',len(allpages))
if __name__=='__main__':build()
