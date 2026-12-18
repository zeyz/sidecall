from collect import *
sites={'CBS':'https://www.cbssports.com/nfl/picks/experts/straight-up/15/','Covers':'https://www.covers.com/nba/moneyline-predictions-picks-dec-18-2026','Roto':'https://www.rotowire.com/hockey/article/expert-nhl-betting-picks-today-thursday-dec-17-152126','SG':'https://www.sportsgambler.com/betting-tips/basketball/golden-state-warriors-vs-toronto-raptors-prediction-odds-6019941/','FOX':'https://www.foxsports.com/stories/nfl/2026-27-nfl-week-15-picks-best-bets-every-game-wills-wagers','BE':'https://www.bettingexpert.com/tips','PW':'https://www.pickswise.com/nhl/predictions/','SM':'https://www.sportsmole.co.uk/football/lazio/preview/frosinone-vs-lazio-prediction-team-news-lineups_611296.html','SI':'https://www.si.com/betting/indiana-vs-byu-best-bets-for-college-football-playoff-first-round-bet-on-lee-beebe-jr-to-torch-byu-defense-01ma02q1tn33'}
def inspect(item):
    name,url=item
    try:
        html=get(url);p=Page(html)
        lines=[' '.join(x.split()) for x in ''.join(p.text).splitlines() if x.strip()]
        if name=='CBS':
            trs=re.findall('<tr[^>]*>.*?</tr>',html,re.S)
            return name+str(re.findall('<th .*?</th>',trs[0],re.S)[1][:550])+str([re.sub(r'\s+',' ',x)[:600] for x in re.findall('<td .*?</td>',trs[3],re.S)[:2]])
        if name=='BE':
            i=html.find('text-blue-felix">Over')
            return name+html[i:i+390]
        if name=='SM':return name+str(re.findall(r'"author"[^}]+',html)[:1])[:360]
        if name=='PW':return name+str([lines[i-3:i+2] for i,x in enumerate(lines) if 'Dec 18' in x][:5])
        if name=='SI':return name+str([lines[i-2:i+4] for i,x in enumerate(lines) if 'Indiana -1.5' in x][:2])[:630]
        hits=[x[:77] for x in lines if re.search(r'(?i)^.{0,36}(?:[+-]\d+(?:\.5)?\b|over \d|under \d|pick:|picks:|best bet|moneyline|spread:|PICK |@ |vs\. |by |Raptors|Toronto)',x) and not re.match(r'[-+]\d\d:',x)]
        return name+str(hits[:24])[:1050]
    except Exception as e:return name+' '+str(e)
with ThreadPoolExecutor(4) as pool:
    for result in pool.map(inspect,sites.items()):print('CHECK',result)