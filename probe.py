import collect as c,more
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(7) as pool:
    c.games=[]
    for job in [pool.submit(c.schedule,l) for l in c.leagues]:
        try:c.games.extend(job.result())
        except Exception:pass
    more.setup(c)
    for source,job in {s:pool.submit(f) for s,f in more.feeds().items()}.items():
        try:
            rows=job.result()
            print('CHECK',source,len(rows),[(r[0]['league'],r[1],r[2],r[3],r[-1]) for r in rows][:4])
        except Exception as e:print('CHECK',source,str(e))
