import pyarrow.parquet as pq,json,re
from pathlib import Path
table=pq.read_table('work/oasst.parquet',columns=['message_id','parent_id','text','role','lang','review_result','deleted','synthetic','rank']).to_pylist()
valid=[r for r in table if r['lang']=='en' and not r['deleted'] and r['review_result'] and not r['synthetic']]
answered={r['parent_id'] for r in valid if r['role']=='assistant'}
q=[r for r in valid if r['message_id'] in answered and r['role']=='prompter' and r['parent_id'] is None]
print('eligible',len(q))
q=[r for r in q if 23<=len(r['text'])<=340 and not re.search(r'http|@|\d{4}|\b(?:depress\w*|suici\w*|medic\w*|therap\w*|financ\w*|sex\w*|weapon\w*|drug\w*|tax|invest\w*|credit|diet\w*|weight|abuse|disord\w*|ai|model|crypto\w*|kill\w*|mental|emergenc\w*|legal|lawyer|hospital|danger|politic\w*|self.harm|injur\w*|gpt|chatgpt|python|code|programming|death|health|pain|trauma|money|business plan|disease|poem|explain|cancer|alcohol|muscle|diagnos\w*)\b',r['text'],re.I)]
print('short',len(q))
Path('work/public_pool.json').write_text(json.dumps(q))
with open('work/qa_short','w') as out:
 for i,r in enumerate(q):
    t=' '.join(r['text'].split())
    if re.search(r'\b(?:life|time management|communication|achieve|goal\w*|respect|trust|leader\w*|strategy|tactic\w*|give up|advice|organisation|procrastinat\w*|productiv\w*|risk\w*|negotiat\w*|ambitio\w*|organize|motiv\w*|improve|best way|conflict|argu\w*|habit\w*|friend\w*|team\w*|job|workplace|colleague\w*|fight|career|boss|angry|anger|confidence|manage|relat\w*|decis\w*|concentrat\w*|disagree\w*|focus\w*|planning|overcome|discipline|compete|rival\w*|pressure|mistake\w*)\b',t,re.I): print(i,t,file=out)
