"""Read the actual dashboard queries, using one common time boundary."""
import json
from urllib.request import urlopen,Request
from collections import Counter
import os,time,itertools

HOST = os.getenv('GRAFANA','http://127.0.0.1:3100')
def query(target,end):
    payload=dict(queries=[dict(target,intervalMs=1000,maxDataPoints=2000)],
                 **{'from':str(end-900000),'to':str(end)})
    # Freeze relative ranges to compare precisely the same completed seconds.
    q=target['query']
    for n in (5,15):
        q=q.replace(f'range(start: -{n}m)', f'range(start: time(v: {(end-n*60000)*1000000}), stop: time(v: {end*1000000}))')
    payload['queries'][0]['query']=q
    req=Request(HOST+'/api/ds/query',json.dumps(payload).encode(),{'Content-Type':'application/json'})
    with urlopen(req, timeout=10) as r:
        result=json.load(r)['results']['A']
    assert not result.get('error'),result
    frames=result['frames']
    return {f['name']:v for frame in frames for f,v in zip(frame['schema']['fields'],frame['data']['values'])}


def run():
    with urlopen(HOST+'/api/dashboards/uid/pens') as r:
        panels=json.load(r)['dashboard']['panels']
    end=(int(time.time())-2)*1000
    data=[query(p['targets'][0],end) for p in panels]
    assert len(data)==7 and all(data)
    for p,d in zip(panels,data):
        print(p['title'],{k:(len(v),v[-1]) for k,v in d.items()})
    for i in [2,4]:
        states=list(data[i].values())[-1]
        print(i,Counter(states),'last 300',Counter(states[-300:]))
        runs=[(state,len(list(g))) for state,g in itertools.groupby(states)]
        print('longest unplanned',max([n for s,n in runs if s=='Unscheduled Downtime'] or [0]))
        length=max([n for s,n in runs if s=="Unscheduled Downtime"] or [0])
        if length:
            offset="".join("D" if s=="Unscheduled Downtime" else "." for s in states).index("D"*length)
            print("Downtime starts at Unix second",end//1000-len(states)+offset)
    line=list(data[2].values())[-1]
    assert len(line)==900
    assert {k:v[0] for k,v in data[3].items()}==dict(Counter(line))
    assert list(data[-1].values())[-1][-1]==line[-300:].count('Productive')
    print("Window ending at Unix second",end//1000)

if __name__=='__main__':
    run()
