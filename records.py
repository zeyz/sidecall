"""Append-only first observations, settled from ESPN final scores."""
import datetime as dt,json,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collect import leagues,ET,get
def result(row,event):
    if str(event.get('id'))!=row['id']:return
    state=event['status']['type']
    if state['name'] in ('STATUS_CANCELED','STATUS_CANCELLED','STATUS_POSTPONED','STATUS_ABANDONED'):return 'V'
    if not state.get('completed') or state['name'] not in ('STATUS_FINAL','STATUS_FULL_TIME'):return
    competitors=event['competitions'][0]['competitors']
    scores={t['team']['displayName']:int(t['score']) for t in competitors}
    if set(scores)!=set(row['teams']) or len(scores)!=2:return
    if row['kind']=='Prediction':
        a,b=row['teams']
        winner='Draw' if scores[a]==scores[b] else max(scores,key=scores.get)
        return 'W' if winner==row['name'] else 'L'
    if row['kind']=='Total':
        side,value=row['line'].split()
        margin=(sum(scores.values())-float(value))*(1 if side=='Over' else -1)
    else:
        margin=2*scores[row['name']]-sum(scores.values())
        if row['kind']=='Spread':margin+=float(row['line'])
    return 'W' if margin>0 else 'L' if margin<0 else 'P'
def capture(history,cards,now):
    seen={(r['id'],r['kind'],r['writer'].casefold()) for r in history}
    for c in cards:
        if not c.get('id') or c.get('previous') or c['start']<=now:continue
        for source in c['sources']:
            if len(source)!=3:continue
            site,url,writer=source
            key=(c['id'],c['kind'],writer.casefold())
            if key in seen:continue
            seen.add(key)
            history.append({**{k:v for k,v in c.items() if k!='sources'},'site':site,'writer':writer,'url':url,'seen':now,'result':'pending'})
def fetch(pair):
    league,date=pair
    url='https://site.api.espn.com/apis/site/v2/sports/'+leagues[league]+'/scoreboard?dates='+date
    try:return json.loads(get(url))['events']
    except Exception as e:print('Score check failed',league,date,str(e));return []
def main():
    dest=Path('public/history.json')
    history=json.loads(dest.read_text()) if dest.exists() else []
    now=int(time.time()*1000)
    capture(history,json.loads(Path('public/board.json').read_text())['cards'],now)
    waiting=[r for r in history if r['result']=='pending' and r['start']<=now]
    dates={(r['league'],dt.datetime.fromtimestamp(r['start']/1000,ET).strftime('%Y%m%d')) for r in waiting if now-r['start']<7*86400000}
    with ThreadPoolExecutor(4) as pool:
        events={str(e['id']):e for batch in pool.map(fetch,sorted(dates)) for e in batch}
    for row in waiting:
        try:
            if row['id'] in events:
                event=events[row['id']]
                outcome=result(row,event)
                if outcome:
                    row['result']=outcome
                    if outcome!='V':
                        scores={x['team']['displayName']:x['score'] for x in event['competitions'][0]['competitors']}
                        row['score']=' – '.join(str(scores[t]) for t in row['teams'])
            if row['result']=='pending' and now-row['start']>=7*86400000:row['result']='V'
        except (ValueError,KeyError,TypeError,IndexError):print('Unresolved event',row['id'])
    dest.write_text(json.dumps(history,ensure_ascii=False,indent=1)+'\n')
    print('Recorded',len(history),'picks,',sum(r['result']=='pending' for r in history),'pending')
if __name__=='__main__':main()