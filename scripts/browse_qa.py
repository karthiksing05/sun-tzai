import json,html,re,requests,time
from pathlib import Path
Path('work').mkdir(exist_ok=True)
store={}
sites={'pm':['team','manager','planning','deadline','priorit','estimate','risk','motivat','conflict','overload','focus','leadership'],
'workplace':['conflict','micromanag','motivat','delegat','teamwork','manager','overload','deadline','priorit','argument'],
'interpersonal':['argument','conflict','defuse','pressure','anger','confront'],
'academia':['procrastin','priorit','motivat','time management','focus'],
'chess':['opponent','strategy','mistake','time trouble','prepare','pressure','stronger'],
'writing':['procrastin','motivat','finish','planning']}
for site in sites:
 cached=Path('work',site+'.json')
 if not cached.exists(): continue
 for r in json.loads(cached.read_text()):
    store[r['link']]=r
for site,terms in sites.items():
 for term in terms:
    try:
        r=requests.get('https://api.stackexchange.com/2.3/search/advanced',params={'site':site,'pagesize':60,'sort':'votes','order':'desc','fromdate':1546300800,'answers':1,'title':term},timeout=20)
        if not r.ok: print(site,term,r.status_code);continue
        x=r.json()
        for q in x['items']:
            if (q.get('answer_count',0)>0 and q.get('content_license')=='CC BY-SA 4.0' and q.get('owner',{}).get('link')):
                store[q['link']]={k:q.get(k) for k in ['question_id','title','link','content_license','answer_count','is_answered']} | {'author':q['owner']['display_name'],'profile':q['owner']['link']}
        Path('work/stack_pool.json').write_text(json.dumps(list(store.values()),ensure_ascii=False))
        print(site,term,len(store),flush=True)
        time.sleep(x.get('backoff',.7))
    except requests.RequestException: continue
