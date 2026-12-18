from collect import *
sites={"Covers":"https://www.covers.com/picks/nba","CBS Sports":"https://www.cbssports.com/nfl/picks/experts/straight-up/","RotoWire":"https://www.rotowire.com/betting/nba/picks/","FOX Sports":"https://www.foxsports.com/betting","Sports Illustrated":"https://www.si.com/betting/nba","VSiN":"https://vsin.com/nba/","Action Network":"https://www.actionnetwork.com/nba/betting-picks","Sportsbook Review":"https://www.sportsbookreview.com/picks/nba/","Sports Betting Dime":"https://www.sportsbettingdime.com/news/nba/","Sports Mole":"https://www.sportsmole.co.uk/football/preview/","ESPN":"https://www.espn.com/espn/betting/","Dimers":"https://www.dimers.com/bet-hub/nba/schedule","SportsGambler":"https://www.sportsgambler.com/betting-tips/basketball/","Pickswise":"https://www.pickswise.com/nba/predictions/","BettingExpert":"https://www.bettingexpert.com/tips","OLBG":"https://www.olbg.com/betting-tips","Winners and Whiners":"https://winnersandwhiners.com/free-picks/","OddsTrader":"https://www.oddstrader.com/nba/picks/"}
def inspect(item):
    name,url=item
    try:
        html=get(url)
        p=Page(html)
        links=list(dict.fromkeys(urljoin(url,x).split('?')[0] for x in p.links if re.search(r'(?i)(-vs-|best-bets|prediction|against-the-spread|nba-picks|best-bet|expert-pick|nfl-week-|picks-today|betting-tips/.*-)',x) and len(x)>32 and urlparse(urljoin(url,x)).hostname==urlparse(url).hostname))
        lines=[' '.join(x.split()) for x in ''.join(p.text).splitlines() if x.strip()]
        sample=[x[:65] for x in lines if re.search(r'^.{0,24}(?:[+-]\d\.5|[Oo]ver \d|[Uu]nder \d|12/18|Dec 18|[Pp]ick:)',x)][:4]
        return name+' '+str(len(html))+' '+str(len(links))+' '+str(links[:3])+' '+str(sample)
    except Exception as e:return name+' '+str(e)
with ThreadPoolExecutor(5) as pool:
    for result in pool.map(inspect,sites.items()):print('CHECK',result)
