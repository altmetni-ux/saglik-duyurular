import datetime as dt
import json, re, sys, time, unicodedata
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urldefrag
from urllib.request import urlopen, Request
from concurrent.futures import ThreadPoolExecutor

OSYM='ÖSYM'
MIN='Sağlık Bakanlığı'
SOURCES={OSYM:'https://www.osym.gov.tr/Duyurular/Index',MIN:'https://yhgm.saglik.gov.tr/TR-10084/duyurular.html'}
OUT=Path('news.json')
def clean(t):
    return ' '.join(t.split())
def fold(t):
    return ''.join(c for c in unicodedata.normalize('NFD',t.lower().replace('ı','i')) if not unicodedata.combining(c))
def relevant(t,source):
    s=fold(t)
    if re.search(r'on lisans|onlisans|ortaogretim|universite|bazi kamu|merkezi yerlestirme|surekli isci|uzmanlik|engelli kamu|ekpss|kura|gorevde yukselme|unvan degisikligi|avukat|dis tabibi|tabip|eczaci|naklen|iller arasi',s):
        return False
    rank='kpss' in s and 'brans' in s and 'sirala' in s and not re.search('on lisans|onlisans|ortaogretim',s)
    ministry='saglik bakanlig' in s or source==MIN
    return rank or (ministry and bool(re.search(r'kpss|sozlesmeli (saglik )?personel|personel (istihdam|alim|dagilim)|\bpdc\b|hemsire|\bebe\b|ebelik',s)))
def valid(url,source):
    try:
        u=urlsplit(url)
        domain='osym.gov.tr' if source==OSYM else 'saglik.gov.tr'
        return u.scheme=='https' and u.hostname and (u.hostname==domain or u.hostname.endswith('.'+domain)) and not u.username
    except ValueError:
        return False
class Parser(HTMLParser):
    def __init__(self,base,source):
        super().__init__();self.base=base;self.source=source;self.href=None;self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            d=dict(attrs);self.href=d.get('href') or '';self.label=d.get('title') or '';self.parts=[]
    def handle_data(self,text):
        if self.href:self.parts.append(text)
    def handle_endtag(self,tag):
        if tag!='a' or not self.href:return
        href=self.href.strip();self.href=None
        if href.startswith(('#','javascript:')):return
        link=urldefrag(urljoin(self.base,href))[0]
        title=clean(' '.join(self.parts)) or clean(self.label)
        if valid(link,self.source) and len(title)>9 and relevant(title,self.source):
            self.links.append(dict(source=self.source,title=title[:300],url=link))
def fetch(url):
    for i in range(2):
        try:
            with urlopen(Request(url,headers={'User-Agent':'Saglik-Duyurular/1.0 (public announcements)','Cache-Control':'no-cache'}),timeout=15) as res:
                data=res.read(6000001)
                if len(data)>6000000:raise ValueError('size')
                return data.decode(res.headers.get_content_charset() or 'utf-8',errors='replace'),res.url
        except Exception:
            if i:raise
            time.sleep(1)
def collect(source):
    try:
        html,base=fetch(SOURCES[source])
        if not valid(base,source):raise ValueError('domain')
        parser=Parser(base,source);parser.feed(html)
        if not parser.links:print('::warning::Eşleşen başlık yok: '+source)
        return parser.links[:25]
    except Exception as e:
        print('::warning::'+source+' okunamadı: '+type(e).__name__);return []
def merge(old,new,today):
    seen=set();rows=[]
    for item in new+old:
        key=item['url'].lower().rstrip('/')
        if key in seen or not valid(item['url'],item['source']):continue
        seen.add(key);rows.append(dict(item,found=item.get('found',today)))
    return sorted(rows,key=lambda x:x['found'],reverse=True)[:60]
def main():
    old=json.loads(OUT.read_text(encoding='utf-8-sig'))['items']
    with ThreadPoolExecutor(2) as pool:
        results=list(pool.map(collect,SOURCES))
    now=dt.datetime.now(dt.timezone(dt.timedelta(hours=3)))
    previous={i['url'].lower().rstrip('/'):i for i in old}
    fresh=[dict(i,found=previous.get(i['url'].lower().rstrip('/'),{}).get('found',now.date().isoformat())) for i in sum(results,[])]
    items=merge(old,fresh,now.date().isoformat())
    if not fresh:
        print('::warning::No matches. Keeping last successful feed.')
        return False
    report=dict(items=items,checked=now.isoformat(timespec='minutes'),matched={name:len(r) for name,r in zip(SOURCES,results)})
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    return True
if __name__=='__main__':sys.exit(0 if main() else 1)
