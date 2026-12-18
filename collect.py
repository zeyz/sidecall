"""Build the public board. No accounts, prices, or private comment text are published."""
import datetime as dt, re, json, urllib.request, os, time
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zoneinfo import ZoneInfo
try: ET=ZoneInfo('America/New_York')
except KeyError: ET=None  # Windows without tzdata uses the local timezone
now=time.time()
day=dt.datetime.fromtimestamp(now,ET).date()
leagues={'NBA':'basketball/nba','WNBA':'basketball/wnba','College basketball':'basketball/mens-college-basketball','Women’s college basketball':'basketball/womens-college-basketball','NFL':'football/nfl','College football':'football/college-football','NHL':'hockey/nhl','MLB':'baseball/mlb','Premier League':'soccer/eng.1','La Liga':'soccer/esp.1','Serie A':'soccer/ita.1','Bundesliga':'soccer/ger.1','Ligue 1':'soccer/fra.1','MLS':'soccer/usa.1','Champions League':'soccer/uefa.champions'}
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Sidecall/2.0 (+https://github.com/zeyz/sidecall)'})
    with urllib.request.urlopen(req,timeout=12) as r:
        return r.read(4000000).decode('utf8','replace')
def clean(s):
    return ' '.join(re.sub('[^a-z0-9]+',' ',s.lower()).split())
def schedule(league):
    dates=day.strftime('%Y%m%d')+'-'+(day+dt.timedelta(days=1)).strftime('%Y%m%d')
    url='https://site.api.espn.com/apis/site/v2/sports/'+leagues[league]+'/scoreboard'
    games=[]
    events=[]
    for date in dates.split('-'):
        try: events.extend(json.loads(get(url+'?dates='+date))['events'])
        except Exception as e: print(league,date,str(e))
    if not events:events=json.loads(get(url))['events']
    events=list({e['id']:e for e in events}.values())
    if events:print(league,len(events),events[0]['date'],events[0]['status']['type']['state'],events[0]['competitions'][0].get('timeValid'))
    for e in events:
        start=dt.datetime.fromisoformat(e['date'].replace('Z','+00:00')).timestamp()
        if not now<start<=now+86400 or e['status']['type']['state']!='pre':continue
        c=e['competitions'][0]
        if c.get('timeValid') is False:continue
        teams=[]
        for t in sorted(c['competitors'],key=lambda x:x['homeAway']):
            team=t['team']
            aliases={clean(team[k]) for k in ('location','name','displayName','shortDisplayName','abbreviation') if team.get(k)}
            teams.append((team['displayName'],{a for a in aliases if len(a)>=3}))
        if len(teams)==2:games.append(dict(league=league,teams=teams,codes=[x['team'].get('abbreviation') for x in sorted(c['competitors'],key=lambda x:x['homeAway'])],start=int(start*1000),id=e['id']))
    print(league,len(games),"eligible")
    return games

class Page(HTMLParser):
    def __init__(self,body):
        super().__init__()
        self.links=[];self.text=[];self.skip=False;self.feed(body)
    def handle_starttag(self,t,attrs):
        if t=='a':self.links.append(dict(attrs).get('href',''))
        if t in ('style','script','noscript'):self.skip=True
        if t in ('p','br','h2','h3','h4','li','div'):self.text.append('\n')
    def handle_endtag(self,t):
        if t in ('style','script','noscript'):self.skip=False
        if t in ('h2','h3','h4','p'):self.text.append('\n')
    def handle_data(self,d):
        if not self.skip:self.text.append(d)

def has(text,alias):return ' '+alias+' ' in ' '+text+' '
def match(games,context,line,article=False):
    line=' '.join(line.replace('−','-').replace('–','-').replace('**','').split())
    if re.search(r'\b(last|yesterday|recap|fade|avoid|not|parlay|first|half|quarter|innings?|period|team total|corners?|sets?|props?|player|yards?|rebounds?|assists?|or draw|both teams)\b|[✅❌&]',line,re.I):return
    context=clean(context)
    matches=[]
    for game in games:
        teams=game['teams']
        both=all(any(has(context,a) for a in aliases) for _,aliases in teams)
        if article and not both:continue
        if both:
            m=re.fullmatch(r'(over|under)\s*(\d+(?:\.\d+)?)\s*(?:points|runs|goals)?(?:\s+[@(].*)?',line,re.I)
            if m:matches.append((game,'Total','',m[1].title()+' '+m[2]))
        for name,aliases in teams:
            for a in sorted(aliases,key=len,reverse=True):
                pattern=r'^(?:the )?'+re.escape(a).replace(r'\ ',r'[\s.-]+')+r'\s*(.*)$'
                m=re.match(pattern,line,re.I)
                if not m:continue
                rest=m[1].strip()
                if re.fullmatch(r'(?:ml|money\s?line|to win)(?:\s*(?:@|[+-]\d{3}|\().*)?',rest,re.I) or (article and not rest):
                    matches.append((game,'Winner',name,''));break
                spread=re.fullmatch(r'([+-]\s*\d{1,2}(?:\.\d+)?)\s*(?:\([+-]\d+\)|@[0-9. ]+|[+-]\d{3})?',rest)
                if spread and float(spread[1].replace(' ',''))!=0:
                    matches.append((game,'Spread',name,spread[1].replace(' ','')));break
    if len(matches)==1:return matches[0]

hosts={'Sports Chat Place':'sportschatplace.com','PickDawgz':'pickdawgz.com',"Doc's Sports":'www.docsports.com','StatSalt':'statsalt.com'}
def index(source):
    site='https://'+hosts[source]+'/'
    links=set()
    sections=['','nba-picks/','nfl-picks/','nhl-picks/','mlb-picks/','college-basketball-picks/','college-football-picks/','wnba-picks/','soccer-picks/']
    if source=="Doc's Sports":sections=['free-picks/'+k+'/' for k,v in [('nhl-hockey','NHL'),('mlb','MLB'),('nfl','NFL')] if any(g['league']==v for g in games)]
    if source=='StatSalt':sections=['free-picks/']
    for section in sections:
        if section and not section.startswith('free-picks/') and not any(section.replace('-picks/','').replace('-',' ') in g['league'].lower() or (section=='soccer-picks/' and leagues[g['league']].startswith('soccer')) for g in games):continue
        try:page=Page(get(site+section))
        except Exception as e:
            print(source,section,str(e));continue
        print(source,section,len(page.links),'links')
        for href in page.links:
            url=urljoin(site,href).split('?')[0].split('#')[0]
            if urlparse(url).hostname!=hosts[source] or not re.search(r'prediction|vs-',url):continue
            context=clean(urlparse(url).path)
            for game in games:
                date=dt.datetime.fromtimestamp(game['start']/1000,ET)
                if not re.search(r'(?<!\d)0?%d-0?%d-(?:%s|%s)(?!\d)'%(date.month,date.day,date.strftime('%Y'),date.strftime('%y')),url) and not re.search(date.strftime('%B').lower()+r'-0?'+str(date.day)+'-'+str(date.year)+r'(?!\d)',url):continue
                if all(any(has(context,a) for a in aliases) for _,aliases in game['teams']):links.add(url)
        time.sleep(.35)
    print(source,len(links),'matching links')
    return sorted(links)[:42]
def article(source,url):
    body=''.join(Page(get(url)).text)
    if source=='StatSalt':
        by=re.search(r"(?i)\bby:\s*([a-z .’'-]{3,48}?)\s*published\s+\d+/",' '.join(body.split()))
        if not by:return []
        results=[]
        for m in re.finditer(r"(?im)^[ \t]*(spread|total|moneyline)\s*:\s*([^\n]{2,90})",body):
            line=re.sub(r"\s*\([+-]\d{3,4}\)$","",m[2].strip())
            result=match(games,urlparse(url).path,line,True)
            if result and result[1]=={'spread':'Spread','total':'Total','moneyline':'Winner'}[m[1].lower()]:
                results.append((*result,source,url,clean(by[1])))
        return results
    if source=="Doc's Sports":
        by=re.search(r"(?im)^\s*by:?\s+([A-Za-z .’'-]{3,48}?)\s+(?:Published|-\s*\d+/|\d+/)",body)
        if not by:return
        for m in re.finditer(r"(?im)^[ \t]*(?:[^\n:]{1,45}['’]s\s+)?(?:spread pick|total pick|prediction|pick|best bet)\s*:\s*(?:take\s+)?([^\n]{2,90})",body):
            line=m[1].strip()
            if source=="Doc's Sports" and ('/nhl-hockey/' in url or '/mlb/' in url):
                line=re.sub(r'\s*\([+-]\d{3,4}\)$',' ML',line)
            line=re.sub(r'\s*\([+-]\d{3,4}\)$','',line)
            if not re.search(r'([+-]\d|\b(?:over|under|ml|moneyline|to win)\b)',line,re.I):continue
            result=match(games,urlparse(url).path,line,True)
            if result:return (*result,source,url,clean(by[1]))
        return
    for m in re.finditer(r"(?im)^[ \t]*([^\n:]{1,55}?)['’]s\s+(?:free\s+)?pick\s*:\s*([^\n]{1,110})",body):
        result=match(games,urlparse(url).path,m[2],True)
        if result:return (*result,source,url,clean(m[1]))
def publish(source):
    output=[]
    for url in index(source):
        try:
            row=article(source,url)
            if isinstance(row,list):output.extend(row)
            elif row:output.append(row)
        except Exception as e:print(source,str(e))
        time.sleep(.65)
    return output
def aggregate(rows):
    votes={}
    for g,kind,name,line,source,url,who in rows:
        key=(g['id'],kind,who)
        pick=(name,line)
        if key in votes and votes[key][:2]!=pick:votes[key]=(None,None,None,None,None)
        elif key not in votes:votes[key]=(name,line,source,url,g)
    cards={}
    for (gid,kind,writer),(name,line,source,url,g) in votes.items():
        if not g:continue
        key=(gid,kind,name,line)
        card=cards.setdefault(key,dict(id=g['id'],start=g['start'],league=g['league'],teams=[t[0] for t in g['teams']],kind=kind,name=name,line=line,sources=[]))
        display={'ESPN predictor':'ESPN Predictor','Dimers model':'Dimers model','iain macmillan':'Iain MacMillan','jonathan o shea':"Jonathan O’Shea"}.get(writer,writer.title())
        card['sources'].append([source,url,display])
    return list(cards.values())
if __name__=='__main__':
    games=[];rows=[];status={}
    with ThreadPoolExecutor(7) as pool:
        jobs={k:pool.submit(schedule,k) for k in leagues}
        for league,job in jobs.items():
            try:games.extend(job.result())
            except Exception as e:print(league,str(e))
        feeds={s:pool.submit(publish,s) for s in hosts}
        import more,sys
        more.setup(sys.modules[__name__])
        feeds.update({s:pool.submit(f) for s,f in more.feeds().items()})
        for source,job in feeds.items():
            try:
                found=job.result();status[source]=len(found);rows.extend(found)
            except Exception as e:status[source]=None;print(source,str(e))
    cards=aggregate(rows)
    print(len(games),'scheduled games',status,len(cards),'unique picks')
    dest=Path('public/board.json')
    if cards and dest.exists():
        prior=json.loads(dest.read_text())
        recent=prior['updated']>(now-3*3600)*1000 or prior.get('snapshot')
        if recent:
            covered={c['league'] for c in cards}
            for old in prior['cards']:
                if old['league'] not in covered and old['start']>now*1000:
                    old.setdefault('previous',prior['updated'])
                    if prior.get('snapshot') or old['previous']>(now-3*3600)*1000:cards.append(old)
    if not cards and dest.exists() and any(c['start']>now*1000 for c in json.loads(dest.read_text())['cards']):
        print('Keeping the last available snapshot')
    else:dest.write_text(json.dumps(dict(updated=int(now*1000),status=status,cards=cards,scheduled=len(games))))
