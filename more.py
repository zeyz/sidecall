"""Source-specific readers. No odds tables are interpreted as analyst picks."""
import re,json,datetime as dt,time
from urllib.parse import urljoin,urlparse
from concurrent.futures import ThreadPoolExecutor
def setup(module):
    global get,Page,ET,games,match,clean,leagues,has
    get,Page,ET,games,match,clean,leagues,has=(getattr(module,k) for k in ('get','Page','ET','games','match','clean','leagues','has'))
def lines(html):
    return [' '.join(x.split()) for x in ''.join(Page(html).text).splitlines() if x.strip()]
def links(url,pattern):
    return list(dict.fromkeys(u for a in Page(get(url)).links if re.search(pattern,a,re.I) and (u:=urljoin(url,a).split('?')[0]) and urlparse(u).hostname==urlparse(url).hostname and u.startswith('https://')))
def moment(g):return dt.datetime.fromtimestamp(g['start']/1000,ET)
def team(g,s):
    names=[name for name,aliases in g['teams'] if clean(s) in aliases or clean(s)==clean(name)]
    return names[0] if len(names)==1 else None
def events(text,league=None,compact=False):
    text=clean(text)
    return [g for g in games if (not league or g['league']==league) and all(any((a.replace(' ','') in text.replace(' ','') if compact and len(a)>=4 else has(text,a)) for a in aliases) for _,aliases in g['teams'])]
def add(out,g,source,url,author,pick):
    if not author or len(author)>55:return
    pick=re.sub(r'\s*\([+-]\d{3,4}[^)]*\)\s*$','',pick.strip()).strip()
    pick=re.sub(r'^O/U Prediction:\s*|^ATS Pick:\s*|^Spread - |^Moneyline - |^Total - ','',pick,flags=re.I)
    res=match([g],' vs '.join(n for n,_ in g['teams']),pick,True)
    if res:out.append((*res,source,url,clean(author)))
def dated(g,text):
    d=moment(g)
    return any(re.search(r'\b'+month+r'\s+0?'+str(d.day)+r'\b',clean(text)) for month in (d.strftime('%b').lower(),d.strftime('%B').lower()))
def author(html):
    m=re.search(r'"author"\s*:\s*\[?\s*\{[^}]{0,450}?"name"\s*:\s*"([^"]{3,50})"',html,re.I)
    if m:return unescape(m[1])
    m=re.search(r'<meta[^>]+name="author"[^>]+content="([^"]{3,50})"',html,re.I)
    if m:return m[1]
def fresh(html,g,days=2):
    m=re.search(r'"datePublished"\s*:\s*"([^"]+)"',html)
    if not m:return False
    try:return 0<g['start']/1000-dt.datetime.fromisoformat(m[1].replace('Z','+00:00')).timestamp()<days*86400
    except ValueError:return False
def pickswise():
    out=[]
    for league,slug in [('NBA','nba'),('NHL','nhl'),('NFL','nfl'),('MLB','mlb'),('College basketball','college-basketball'),('College football','college-football')]:
        if not any(g['league']==league for g in games):continue
        url='https://www.pickswise.com/'+slug+'/predictions/'
        try:ls=lines(get(url))
        except Exception:continue
        for i,line in enumerate(ls):
            if i<3 or i+1>=len(ls) or not re.search(r'\d:\d\d [AP]M',line):continue
            found=events(ls[i-1],league,True)
            if len(found)!=1:continue
            g=found[0];d=moment(g)
            if d.strftime('%b ')+str(d.day)+d.strftime('%I:%M %p').lstrip('0') not in line:continue
            if ls[i-2] not in ['High','Medium','Low'] or len(ls[i-3].split())<2:continue
            if re.match(r'^(Spread - |Puck Line - |Moneyline - |Total - |Over |Under )',ls[i+1]):add(out,g,'Pickswise',url,ls[i-3],ls[i+1])
    return out
def dimers():
    out=[]
    for league in ['NBA','NHL','NFL','MLB']:
        if not any(g['league']==league for g in games):continue
        url='https://www.dimers.com/bet-hub/'+league.lower()+'/schedule'
        try:ls=lines(get(url))
        except Exception:continue
        for i,line in enumerate(ls[:-2]):
            if not line.endswith(' ET'):continue
            sides=[re.fullmatch(r'(.+?) (\d+(?:\.\d+)?)%.*',s) for s in ls[i+1:i+3]]
            if not all(sides):continue
            for g in games:
                d=moment(g)
                if g['league']!=league or line!=d.strftime('%b ')+str(d.day)+', '+d.strftime('%I:%M %p ET').lstrip('0'):continue
                names=[team(g,x[1]) for x in sides]
                if not all(names) or len(set(names))!=2:continue
                j=max(range(2),key=lambda k:float(sides[k][2]))
                if float(sides[j][2])>50:out.append((g,'Forecast',names[j],'','Dimers',url,'Dimers model'))
    return out
def espn():
    out=[]
    for g in games:
        if g['league'] not in ['NFL','College football','NBA','College basketball','WNBA','Women’s college basketball']:continue
        try:
            url='https://site.api.espn.com/apis/site/v2/sports/'+leagues[g['league']]+'/summary?event='+g['id']
            j=json.loads(get(url))
            pr=j.get('predictor') or {}
            if not pr:continue
            teams={str(t['team']['id']):t['team']['displayName'] for t in j['header']['competitions'][0]['competitors']}
            fav=max([pr['homeTeam'],pr['awayTeam']],key=lambda t:float(t['gameProjection']))
            name=teams[str(fav['id'])]
            if float(fav['gameProjection'])>50 and name in [t[0] for t in g['teams']]:
                out.append((g,'Forecast',name,'','ESPN','https://www.espn.com/'+leagues[g['league']].split('/')[-1]+'/game/_/gameId/'+g['id'],'ESPN predictor'))
        except Exception:continue
        finally:time.sleep(.25)
    return out

from html import unescape
def unique(text,league=None):
    options=events(text,league)
    if len(options)==1:return options[0]
def cbs():
    out=[]
    gs=[g for g in games if g['league']=='NFL']
    if not gs:return out
    url=next(iter(links('https://www.cbssports.com/nfl/picks/experts/',r'/straight-up/\d+/')),None)
    if not url:return out
    trs=re.findall('<tr[^>]*>.*?</tr>',get(url),re.S)
    names=[]
    for cell in re.findall('<th .*?</th>',trs[0],re.S):
        if 'AuthorHeadshotAndName' not in cell:continue
        words=re.findall(r'>([A-Za-z.\'’ -]+)<',cell)
        words=[s.strip() for s in words if s.strip()]
        names.append(' '.join(words[:2]) if words and ' ' not in words[0] else (words[0] if words else ''))
    for tr in trs:
        cells=re.findall('<td .*?</td>',tr,re.S)
        if not names or len(cells)!=1+len(names):continue
        m=re.search(r'NFL_(\d+)_(\w+)@(\w+)/',cells[0])
        if not m:continue
        for g in gs:
            if moment(g).strftime('%Y%m%d')!=m[1] or g['codes']!=[m[2],m[3]]:continue
            for who,cell in zip(names,cells[1:]):
                pick=re.search(r'href="/nfl/teams/(\w+)/',cell)
                if pick and pick[1] in g['codes'] and len(who.split()) in (2,3):
                    out.append((g,'Winner',g['teams'][g['codes'].index(pick[1])][0],'','CBS Sports',url,clean(who)))
    return out
def covers():
    out=[]
    for league in ('NBA','NHL','NFL','MLB'):
        if not any(g['league']==league for g in games):continue
        url='https://www.covers.com/picks/'+league.lower()
        try:urls=links(url,r'/(?:nba|nhl|nfl|mlb)/(?:moneyline|against-the-spread|over-under).*picks-')
        except Exception:continue
        for link in urls[:8]:
            gs=[g for g in games if g['league']==league and dated(g,link) and str(moment(g).year) in link]
            if not gs:continue
            html=get(link);ls=lines(html)
            who=author(html) or next((ls[i-1] for i,x in enumerate(ls) if 'Betting Analyst' in x and i),None)
            if not who:continue
            for x in ls:
                m=re.fullmatch(r'(.{2,36} vs\.? .{2,36}): (.{2,55})',x,re.I)
                if not m:continue
                g=unique(m[1],league)
                if g not in gs:continue
                pick=re.sub(r'\s*\(?[+-]\d{3,4}\)?$','',m[2])
                if 'moneyline' not in link and team(g,pick):continue
                add(out,g,'Covers',link,who,pick)
    return out
def sportsmole():
    out=[]
    for url in links('https://www.sportsmole.co.uk/football/preview/',r'/preview/.+-vs-.+-prediction-'):
        g=unique(urlparse(url).path)
        if not g or not leagues[g['league']].startswith('soccer') or g['league']=='Champions League':continue
        html=get(url);who=author(html);ls=lines(html)
        if not who or not any(dated(g,x) and str(moment(g).year) in x and re.search(r'\d(pm|am)',x) for x in ls):continue
        for x in ls:
            m=re.fullmatch(r'We say: (.+?) (\d+)-(\d+) (.+)',x)
            if not m:continue
            a,b=team(g,m[1]),team(g,m[4])
            if not a or not b or a==b:continue
            winner=a if int(m[2])>int(m[3]) else b if int(m[3])>int(m[2]) else 'Draw'
            out.append((g,'Prediction',winner,'','Sports Mole',url,clean(who)))
    return out
def articles(source):
    config={
      'Sports Illustrated':(['https://www.si.com/betting'],r'/betting/.*-vs-.*(?:best-bets|prediction|picks)'),
      'SportsGambler':(['https://www.sportsgambler.com/betting-tips/'+k+'/' for k in ('basketball','ice-hockey','american-football','baseball','football')],r'/betting-tips/[^/]+/.*-vs-.*-prediction-odds-'),
      'Sports Betting Dime':(['https://www.sportsbettingdime.com/news/'+k+'/' for k in ('nba','nhl','nfl','ncaaf','ncaab')],r'/news/[^/]+/.*-vs-.*picks'),
      'Sportsbook Review':(['https://www.sportsbookreview.com/picks/'+k+'/' for k in ('nba','nhl','nfl','college-football','college-basketball')],r'/picks/[^/]+/.*-vs-.*prediction'),
    }
    sections,pattern=config[source];out=[];seen=set()
    for section in sections:
        try:urls=links(section,pattern)
        except Exception:continue
        for url in urls:
            g=unique(urlparse(url).path)
            if g is None or url in seen or len(seen)>=32:continue
            if source in ('Sports Betting Dime','Sportsbook Review') and not dated(g,url):continue
            seen.add(url)
            try:
                time.sleep(.35)
                html=get(url);ls=lines(html)
                if not fresh(html,g,4 if g['league']=='NFL' else 2):continue
                who=author(html)
                if source=='SportsGambler':
                    if section.rstrip('/').split('/')[-1]!={'hockey':'ice-hockey','soccer':'football','football':'american-football'}.get(leagues[g['league']].split('/')[0],leagues[g['league']].split('/')[0]):continue
                    who=next((x[3:].split(',')[0].split(' |')[0] for x in ls if x.startswith('By ') and 'Published' in x),who)
                    for i,x in enumerate(ls):
                        if x=='Best Bet' and i+1<len(ls):
                            add(out,g,source,url,who,ls[i+1].split(' @ ')[0]);break
                elif source=='Sports Illustrated':
                    for i,x in enumerate(ls):
                        if x.lower().endswith('best bets') and g in events(x):
                            for line in ls[i+1:i+7]:
                                if re.search(r'\([+-]\d+\)$',line):add(out,g,source,url,who,line)
                elif source=='Sports Betting Dime':
                    for line in ls:
                        if re.match(r'^(ATS Pick|O/U Prediction):',line):add(out,g,source,url,who,line)
                elif source=='Sportsbook Review':
                    if not who:
                        m=re.search(r'"author"\s*:\s*\[\{"@id":"https://www.sportsbookreview.com/writers/([^/]+)/',html)
                        if m:who=m[1]
                    for i,x in enumerate(ls):
                        if x.startswith('Picks submitted:'):
                            for j in range(max(0,i-16),i):
                                if re.match(r'^[+-]\d+ via ',ls[j+1]):add(out,g,source,url,who,ls[j])
            except Exception as e:print(source,str(e)[:80])
    return out
def fox():
    out=[]
    for url in links('https://www.foxsports.com/betting',r'/stories/.*(?:best-bets|wills-wagers|expert-picks)')[:10]:
        html=get(url);g=None
        for line in lines(html):
            if ' @ ' in line and len(line)<75:g=unique(line)
            if not g or not fresh(html,g,7):continue
            m=re.match(r"^(Hill|Fallica)['’]s Picks?: (.+)",line)
            if m:
                for s in m[2].split(', '):add(out,g,'FOX Sports',url,{'Hill':'Will Hill','Fallica':'Chris Fallica'}[m[1]],s)
    return out
def roto():
    out=[]
    for url in links('https://www.rotowire.com/betting/',r'/(?:basketball|hockey|football|cfootball|baseball|cbb)/article/.*(?:best-bets|betting-picks|best-nba-bets)')[:14]:
        if not any(dated(g,url) for g in games):continue
        html=get(url);who=author(html);ls=lines(html)
        for i,line in enumerate(ls):
            if not re.fullmatch(r'.{2,55} \([+-]\d{3,4} at [^)]*\)',line):continue
            g=None
            for prev in reversed(ls[max(0,i-12):i]):
                g=unique(prev)
                if g:break
            if g and dated(g,url) and fresh(html,g):
                add(out,g,'RotoWire',url,who,line)
    return out
def expert():
    out=[];url='https://www.bettingexpert.com/tips'
    html=get(url)
    for m in re.finditer(r'href="((?:football|ice-hockey|basketball|baseball|american-football)/[^"]+-vs-[^"]+)">.{0,1400}?text-blue-felix">([^<]+)</span></div><span[^>]*>([^<]+)</span>',html):
        g=unique(m[1])
        if g and moment(g).date()==dt.datetime.now(ET).date() and re.match(r'^(?:Over|Under) \d+\.5 (?:goals|points|runs)$',m[2],re.I):
            add(out,g,'bettingexpert',urljoin(url,m[1]),'BE '+m[3],m[2])
    return out
def feeds():
    return {'Pickswise':pickswise,'CBS Sports':cbs,'Covers':covers,'Sports Mole':sportsmole,'FOX Sports':fox,'RotoWire':roto,'bettingexpert':expert,'ESPN':espn,'Dimers':dimers,
            **{s:(lambda s=s:articles(s)) for s in ('Sports Illustrated','SportsGambler','Sports Betting Dime','Sportsbook Review')}}
