"""Public source readers. Only fixed endpoints are fetched. All results are unverified leads."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone, date
from email.utils import parsedate_to_datetime
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urlencode, urlsplit, urljoin, unquote
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import json, re, time, threading, random, os
import xml.etree.ElementTree as ET

CN=timezone(timedelta(hours=8))
def now(): return datetime.now(CN)
def today(): return now().date().isoformat()
def stamp(): return now().isoformat(timespec='seconds')
def clean(s,n=480):
    return ' '.join(unescape(re.sub(r'<[^>]{1,400}>',' ',str(s or ''))).split())[:n]
def linkok(u):
    try:
        p=urlsplit(u)
        return bool(p.scheme=='https' and p.hostname and not p.username and not p.password and len(u)<2400)
    except ValueError:return False
def norm(u):
    p=urlsplit(u)
    return ((p.hostname or '').removeprefix('www.')+unquote(p.path).rstrip('/')+('?' +p.query if p.query and not p.query.startswith('utm_') else '')).lower()
def keys(r):
    k=['u:'+norm(r['url'])]
    if r.get('doi'):k.append('d:'+r['doi'].lower().strip().removeprefix('https://doi.org/'))
    if r.get('patent'):k.append('p:'+re.sub(r'\W','',r['patent'].lower()))
    raw=r.get('originalTitle',r['title'])
    if r.get('source','').startswith('新闻 · '):raw=raw.rsplit(' - ',1)[0]
    if re.search(r'nippon ceramo',raw,re.I) and re.search(r'india',raw,re.I) and re.search('launch|introduce|brings',raw,re.I):
        k.append('event:nippon-ceramo-india-'+(r.get('date','') if r.get('date','')[:4].isdigit() else r.get('addedAt',''))[:4])
    if re.search(r'akzonobel',raw,re.I) and re.search(r'self.renewing|renewing its own surface',raw,re.I) and re.search('yacht',raw,re.I):
        k.append('event:akzonobel-renewal-'+(r.get('date','') if r.get('date','')[:4].isdigit() else r.get('addedAt',''))[:4])
    title=re.sub(r'\W','',raw.lower())
    if len(title)>17 or len(title)>9 and re.search('[一-龥]',title):k.append('t:'+title)
    return k
def request(url,headers=None):
    req=Request(url,headers={'User-Agent':'ShipCoatingReport/3.2 (public technical literature reader)',**(headers or {})})
    with urlopen(req,timeout=14) as resp:
        data=resp.read(4500001)
    if len(data)>4500000:raise ValueError('响应超过限制')
    return data
_gate=threading.Lock()
_next={}
_limited=set()
def fetch(url):
    host=urlsplit(url).hostname
    for attempt in range(2):
        with _gate:
            if host in _limited:raise ValueError('来源限流，本轮暂停')
            slot=max(time.monotonic(),_next.get(host,0))
            _next[host]=slot+1.15
        if slot>time.monotonic():time.sleep(max(0,slot-time.monotonic()))
        try:return request(url)
        except HTTPError as e:
            if e.code==429:
                with _gate:_limited.add(host)
                raise
            if attempt or e.code<500:raise
        except (TimeoutError,OSError):
            if attempt:raise
        time.sleep(2+random.random())
def is_ship(t):
    return bool(re.search(r'\b(?:ships?|hulls?|maritime|marine|vessels?|shipyards?|yachts?|tankers?|shipbuilding|ballast|seawater|subsea|shipsides?|oceangoing|underwater)\b|船|海洋|压载舱|海工|造船|修船',t,re.I))
def is_coating(t):
    return bool(re.search(r'coatings?|paints?|painting|anti.foul|antifoul|biofoul|fouling.release|corrosion|blasting|water.?jet|paint removal|coating removal|derusting|rust cleaning|ship.{0,10}blast|rust removal|hull.{0,18}clean|in.water clean|冲砂|喷砂|涂料|涂层|喷涂|涂装|除锈|除漆|污损|防污|防腐|船体清洗|喷砂|PSPC',t,re.I))
def relevant(t):
    return is_ship(t) and is_coating(t) and not re.search(r'corrosion of bare|membrane|wastewater|biomedic|surgic|sensor for|\bretraction\b|\bseeds?\b|microplastics in|desalination|\bbone\b|dental|tumou?r|textile',t,re.I)
def row(source,kind,title,url,dt='',**kw):
    title=clean(title,360)
    return dict(id='feed-'+sha256(norm(url).encode()).hexdigest()[:18],source=source,type=kind,title=title,originalTitle=title,url=url,
        date=dt or '日期待核',addedAt=today(),grade='题录线索',stage='待评估',verification='自动收录 · 正文待核',tags=[],
        limitation='建议先核实来源、试验条件及适用范围。',**kw)
def valid_day(d):
    try:return date.fromisoformat(d).isoformat()
    except (ValueError,TypeError):return ''
# 每个方向独立检索。海事资料与跨行业技术分别筛选。
MARINE=[
 ('船舶防污','marine antifouling coatings'),('船体喷涂','ship hull painting robot'),
 ('船舶防腐','marine anticorrosion coatings'),('水下清洗','robotic ship hull cleaning biofouling'),
 ('激光除漆','ship steel laser cleaning paint removal'),('水射流除锈','ship hull waterjet rust removal'),
 ('舱室涂层','ballast tank protective coating corrosion'),('膜厚与缺陷','ship coating film thickness inspection defects')]
TRANSFER=[
 ('冲砂机器人','robotic grit blasting steel bridge'),('少飞漆喷涂','overspray free automotive paint application'),
 ('在线测厚','non contact wet paint thickness terahertz'),
 ('表面轮廓','abrasive blasting steel surface roughness machine vision'),
 ('曲面喷涂','spray painting robot trajectory film thickness uniformity'),
 ('回收控尘','vacuum abrasive blasting dust recovery surface preparation'),
 ('冲砂监测','abrasive blasting nozzle process monitoring vibration'),
 ('激光除漆','laser paint removal steel monitoring substrate damage'),
 ('视觉质检','automotive paint coating surface defect detection machine vision')]
EXCLUDE=r'cement coatings|membrane|biomedic|wastewater|desalination|dental|orthodont|tissue|zirconia|implant|osseointeg|prosthe|surgic|teeth|enamel bond|hydroxyapatite|cementation|blast.*adhesi|explosive|tunnel blasting|micro.abrasive|thermal barrier coating|retraction|retracted|artwork|paint identification|paint sensors|aerosol therapy|resin cement|street art|concrete demolition|heat exchanger|glass ionomer|textile|\b(?:tooth|bone|teeth|tumou?r|dentist|soil|orthopedic|microplastics|stent)\b'
RULES=[
 ('冲砂监测','表面处理',r'blast(?:ing|ed)',r'vibration|monitor|strain gauge|nozzle|sensor','评估磨料喷射异常提示，核对末端读数与清洁度。'),
 ('自动冲砂','表面处理',r'blast(?:ing|ed)',r'robot|automat','评估大型钢结构处理，核对遮挡和补做工时。'),
 ('表面轮廓','质量检测',r'blast(?:ing|ed)',r'roughness|machine vision|profilometry','同位置对照实测表面轮廓和光照变化。'),
 ('回收控尘','环保法规',r'abrasive.blast|grit.blast|sand.?blast',r'dust|recover|recycl|exposure','核对磨料及旧漆废物的成分、回收边界与暴露风险。'),
 ('激光除漆','表面处理',r'laser',r'paint (?:stripping|removal)|(?:paint|coating).*cleaning|cleaning.*(?:paint|coating)|removal of .*paint','比较除漆完整性、基材损伤与废气控制条件。'),
 ('少飞漆喷涂','涂装工艺',r'paint|coating|spray',r'overspray|drop.on.demand|jet.print','核实船用漆料的适配性、边界质量和材料利用率。'),
 ('漆膜检测','质量检测',r'paint|coating',r'terahertz|THz|defect (?:recognition|detection)|non.contact|machine vision','复核多层漆膜、曲面和现场照明对测量的影响。'),
 ('曲面喷涂','涂装工艺',r'spray.?paint|paint.*robot|spray.*robot',r'path|trajector|adaptive|optimization|film thickness|point cloud','比较曲板试件的干膜合格率、补涂面积和工时。'),
 ('喷房气流','环保法规',r'paint booth|spray booth',r'airflow|ventilat|filtration|flow field','复核船舶分段涂装时的空间和通风条件。')]
def classify(t,cross):
    t=re.sub('[–—‐]','-',t)
    if re.search(EXCLUDE,t,re.I):return None
    if not cross:
        if not relevant(t):return None
        if not re.search(r'coat|paint|foul|blast|cleaning|derust|rust removal|water.?jet|涂|喷砂|冲砂|除锈|清洗',t,re.I):return None
        return dict(stream='ship')
    if is_ship(t) or re.search(r'ceiling painting|additive manufactur|paint removal from plastic|wall painting robot|blast.*mining|ceramic restor|spray drying|plasma spray|paint mist particles|art conservation|explosion|blasting vibration.*rock|rock blast|mine blast|bench blasting|underground|seismic|quarry|stone blasting|blast furnace',t,re.I):return None
    for task,field,process,method,hint in RULES:
        if re.search(process,t,re.I) and re.search(method,t,re.I):
            if task=='激光除漆' and not re.search(r'steel|monitor|damage|robot|sensor|control system|automotive|turbine|in situ|machine learning|real.time|selective|on.line',t,re.I):continue
            if 'blast' in process and not re.search(r'grit.blast|sand.?blast|abrasive.blast|shot.?blast|steel.*blast|blast.*steel|blast.*nozzle|blast.*surface|dust.*blasting',t,re.I):continue
            sector=next((label for pat,label in [('automotive|car body','汽车制造'),('wind turbine|wind blade','风电叶片'),('bridge','钢桥'),('aerospace|aircraft','航空'),('storage tank','储罐'),('blasting|blasted','工业表面处理')] if re.search(pat,t,re.I)),'通用工业')
            return dict(stream='cross',sector=sector,fields=[field],tags=[task,sector]+(['喷砂','冲砂'] if 'blast' in process else []),relevance=hint)
    return None
def academic(spec,source):
    query,kind=spec
    oa=kind=='oa'; cross=kind=='cross'
    days=730 if cross else 60 if oa else 30
    since=(now().date()-timedelta(days=days)).isoformat()
    if oa:
        args={'filter':f'title.search:{query},from_publication_date:{since},to_publication_date:{today()}','sort':'publication_date:desc','per_page':30,'select':'doi,title,publication_date,primary_location,authorships,is_retracted'}
        if os.environ.get('OPENALEX_API_KEY'):args['api_key']=os.environ['OPENALEX_API_KEY']
        items=json.loads(fetch('https://api.openalex.org/works?'+urlencode(args)))['results']
    else:
        key='pub-date' if cross else 'online-pub-date'
        scope=f'from-{key}:{since},until-{key}:{today()}'+('' if cross else ',type:journal-article')
        args={'query.title':query,'filter':scope,'rows':25,'select':'DOI,title,published,published-online,container-title,author,URL'}
        items=json.loads(fetch('https://api.crossref.org/works?'+urlencode(args)))['message']['items']
    if not isinstance(items,list):raise ValueError('未取得题录列表')
    found=[]
    for a in items:
        if not isinstance(a,dict) or a.get('is_retracted'):continue
        t=clean((a.get('title') or '') if oa else (a.get('title') or [''])[0],410)
        doi=re.sub(r'^https?://(?:dx\.)?doi\.org/','',str(a.get('doi' if oa else 'DOI') or '').lower())
        hint=classify(t,cross)
        if not hint or not re.fullmatch(r'10\.\d{4,9}/[^\s<>]{1,210}',doi):continue
        def when(k):
            parts=(a.get(k) or {}).get('date-parts') or [[]]
            return '-'.join(str(v).zfill(2) for v in parts[0][:3])
        dt=a.get('publication_date') if oa else when('published' if cross else 'published-online')
        if not dt or not re.fullmatch(r'\d{4}(?:-\d\d){0,2}',dt) or len(dt)<10 and not cross:continue
        if dt<since[:len(dt)] or dt>today() or not valid_day((dt+'-01-01')[:10]):continue
        if oa:
            org=clean((((a.get('primary_location') or {}).get('source') or {}).get('display_name') or ''),150)
            authors=[(v.get('author') or {}).get('display_name','') for v in (a.get('authorships') or [])[:8]]
        else:
            org=clean((a.get('container-title') or [''])[0],150)
            authors=[v.get('name') or ' '.join(filter(None,[v.get('given'),v.get('family')])) for v in (a.get('author') or [])[:8]]
        item=row(source,'跨行业线索' if cross else '学术题录',t,'https://doi.org/'+doi,dt,doi=doi,authors=clean('、'.join(filter(None,authors)),360),institution=org,
                 firstOnline='待核' if oa else when('published-online') or '待核',
                 summary=hint.get('relevance') or '学术题录 · '+(org or '刊物待核')+'。需回看原文。')
        item.update(hint)
        item['id']=('cross-' if cross else 'online-')+doi
        if not cross:item['tags']=[source.split(' · ')[-1]]
        if cross:item.update(stage='船用待验证',limitation='仅题名匹配，船用情况待查。已有同类船用研究的可能性需单独核实。')
        found.append(item)
    return len(items),found
def rss(q,source):
    if q.startswith('https:'):url=q
    else:url='https://news.google.com/rss/search?'+urlencode(dict(q=q,hl='zh-CN' if '船' in q else 'en-US',gl='CN' if '船' in q else 'US',ceid='CN:zh-Hans' if '船' in q else 'US:en'))
    root=ET.fromstring(fetch(url))
    if root.tag.split('}')[-1] not in ('rss','RDF','feed'):raise ValueError('信息源非订阅格式')
    items=root.findall('.//{*}item')
    found=[]
    for i in items:
        val=lambda key:clean(i.findtext('{*}'+key),2300)
        title=val('title').split('Pages ')[-1] if 'Pages ' in val('title') else val('title')
        title=re.sub(r'^\d+: ','',title)
        dt=val('pubDate') or val('date')
        try:day=date.fromisoformat(dt)
        except ValueError:
            try:day=parsedate_to_datetime(dt).date()
            except Exception: continue
        if not 0<=(now().date()-day).days<=90 or not relevant(title):continue
        if '新闻' in source and re.search(r'revenue|stock price|quarterly|market size|market outlook|market share|股价|年度财务|营收|市值',title,re.I):continue
        if '新闻' in source and not re.search('Jotun|AkzoNobel|PPG|Hempel|Damen|Chugoku|Nippon|Sherwin|International Paint|佐敦|海虹|中涂|阿克苏|立邦|船舶|船厂|海洋涂料|机器人|船体|船用|船级社|IACS|ABS |CCS |DNV|LR |Lloyd|BV |patent|专利',title,re.I):continue
        origin=val('source') or source
        found.append(row(source,'期刊论文' if 'MDPI' in source else '行业资讯',title,val('link'),str(day),institution=origin,summary=origin+' · 订阅标题线索，需回看发布方原文。'))
    if items and not any(i.findtext('{*}link') and i.findtext('{*}title') for i in items):raise ValueError('订阅字段变化')
    return len(items),sorted(found,key=lambda x:x['date'],reverse=True)[:16]
class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.items=[];self.u='';self.buf=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':self.u=dict(attrs).get('href') or '';self.buf=[]
    def handle_data(self,d):
        if self.u:self.buf.append(d)
    def handle_endtag(self,tag):
        if tag=='a' and self.u:
            self.items.append((self.u,clean(' '.join(self.buf),350)));self.u=''
def anchors(raw):
    a=Links();a.feed(raw.decode('utf-8','replace'));return a.items
def index(spec,source):
    url,pattern=spec
    entries={}; host=urlsplit(url).hostname
    for href,t in anchors(fetch(url)):
        u=urljoin(url,href)
        if not t or not linkok(u) or urlsplit(u).hostname!=host or not re.search(pattern,u,re.I):continue
        if u not in entries or len(t)<len(entries[u]):entries[u]=t
    if not entries:raise ValueError('页面结构变化，未读到目录')
    found=[]
    for u,t in entries.items():
        if not (relevant(t) or (is_coating(t) and source!='Coatings World') or ('Nippon Paint Marine' in t)):continue
        found.append(row(source,'行业资讯' if source=='Coatings World' else '机构公告',t,u,summary='从'+source+'公开目录发现，来源发布日期及全文待核。'))
    return len(entries),found[:12]
def imo(q,source):
    url='https://www.imo.org/en/mediacentre/meetingsummaries/pages/'+q+'-default.aspx'
    links=[]
    for href,t in anchors(fetch(url)):
        u=urljoin(url,href)
        if re.search('^'+q+r'\s+\d+(?:st|th|nd|rd) session',t,re.I) and urlsplit(u).hostname=='www.imo.org' and linkok(u) and u not in [a[0] for a in links]:links.append((u,t))
    if not links:raise ValueError('未读取到会议列表')
    found=[]
    for u,t in links[:3]:
        html=fetch(u).decode('utf8','replace')
        body=clean(re.sub(r'<(style|script).*?</\1>','',html,flags=re.S|re.I),300000)
        if len(body)<1000 or 'MeetingSummaries' not in body.replace(' ',''):raise ValueError('会议纪要格式变化')
        if re.search('biofouling|anti.fouling|protective coatings|in-water cleaning|PSPC',body,re.I):
            found.append(row(source,'法规与指引',t+' · 涂装或污损相关议题',u,summary='会议纪要命中相关关键词，请核实决定内容、适用对象和生效状态。'))
    return len(links[:3]),found
SOURCES=[
 *[('Crossref · '+n,academic,(q,'ship')) for n,q in MARINE],
 ('OpenAlex · 海洋防污',academic,('marine antifouling','oa')),
 *[('跨行业 · '+n,academic,(q,'cross')) for n,q in TRANSFER],
 ('MDPI · JMSE',rss,'https://www.mdpi.com/rss/journal/jmse'),
 ('IMO · MEPC',imo,'mepc'),('IMO · PPR',imo,'ppr'),
 ('CCS 中国船级社',index,('https://www.ccs.org.cn/ccswz/',r'articleDetail')),
 ('DNV',index,('https://www.dnv.com/maritime/news/',r'/news/20\d\d/')),
 ('ABS',index,('https://ww2.eagle.org/en/news/press-room.html',r'/regulatory-updates/|/press-releases/')),
 ('Coatings World',index,('https://www.coatingsworld.com/topics/marine-coatings/',r'/breaking-news/|/online-exclusives/')),
 ('新闻 · 国际厂商',rss,'(Jotun OR Hempel OR AkzoNobel OR PPG OR Chugoku OR Nippon OR Damen) (marine coatings OR hull coating)'),
 ('新闻 · 中文施工',rss,'船厂 喷砂 OR 涂装机器人 OR 船舶冲砂 OR 船体清洗'),
 ('新闻 · 国内船厂',rss,'船舶涂装 OR 船舶除锈机器人 OR 船用防污涂料'),
 ('新闻 · 船级社',rss,'(IACS OR DNV OR ABS OR CCS OR Lloyd) (biofouling OR hull cleaning OR marine coatings)'),
 ('新闻 · 专利',rss,'(marine antifouling OR hull coating OR ship painting robot) patent'),
]
def collect(one):
    name,method,arg=one
    log=dict(name=name,checked=0,matched=0,added=0,status='ok',time=stamp())
    try:
        n,found=method(arg,name)
        if found and not any(linkok(r['url']) for r in found):raise ValueError('链接格式异常')
        found=[r for r in found if linkok(r['url']) and len(r['title'])>5]
        for r in found:
            if r['type']!='学术题录' and r['type']!='跨行业线索':r.setdefault('stream','ship')
        return dict(log,checked=n,matched=len(found)),found
    except HTTPError as exc:err='HTTP '+str(exc.code)+(' · 接口限流' if exc.code==429 else '')
    except (KeyError,ET.ParseError,json.JSONDecodeError,TypeError):err='字段或页面格式已变化'
    except ValueError as exc:err='源数据无法识别' if method==academic else clean(exc,85)
    except Exception as exc:err='网络或解析失败 · '+type(exc).__name__
    return dict(log,status='failed',error=err),[]
def gather():
    # Stagger queries to the same service and preserve source priority when merging.
    def group(batch):
        outs=[]
        for one in batch:
            outs.append(collect(one))
        return outs
    grouped={}
    for item in SOURCES:grouped.setdefault(item[1].__name__ if item[1] in (academic,imo) else item[0].split(' · ')[0],[]).append(item)
    with ThreadPoolExecutor(max_workers=7) as pool:
        out=[x for g in pool.map(group,grouped.values()) for x in g]
    return out
