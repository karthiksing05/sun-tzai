"""The serving and training boundary. No reference text or planning labels in user input."""
from pathlib import Path
import re,sys,functools,unicodedata
sys.path.insert(0,'code')
from prepare import words,rows,save,digest,corpus
from voice import has_frame

GUIDE=('Give direct, peaceful counsel in the terse, strategic voice of The Art of War. '
       'Write original words for this decision. Use a concrete image only when it clarifies the choice. '
       'Return just the advice. No name, preface, attribution, analysis, quotation marks or explanation.')
FIELDS=['relevance','judgment','voice','directness','originality']
def chat(q,guided=True):
    return ([{'role':'system','content':GUIDE}] if guided else [])+[{'role':'user','content':q}]
def ids(tok,q,guided=True):
    s=tok.apply_chat_template(chat(q,guided),tokenize=True,enable_thinking=False,
            add_generation_prompt=True,return_dict=False)
    return list(s.input_ids if hasattr(s,'input_ids') else s)
def ngrams(t,n):
    return {tuple(t[i:i+n]) for i in range(len(t)-n+1)}
@functools.lru_cache(None)
def index(n):
    return set().union(*(ngrams(words(x['answer']),n) for x in corpus().values()))
@functools.lru_cache(None)
def lookup():
    return {tuple(words(x['answer'])):(s,x['answer']) for s,x in corpus().items()}
def framed(text):
    return has_frame(text) or bool(re.search(
        r'(?i)\b(?:the art of war|master sun|sun t[zs][uŭ]|as an? (?:strategist|general|ai)|'
        r'if i were|in the style of|this (?:maxim|passage|verse)|i (?:would|will) advise|'
        r'the answer is|here.s (?:the|my) advice|in conclusion|as requested|ai language model)\b|'
        r'(?im:^\s*(?:#{1,4}|\*\*|[-*] |[0-9]+[.)] |(?:answer|final|dilemma|advice|principle|strateg[yic]+|analysis|thought)\s*[:|]))|'
        r'<\|?|\|>|[\u4e00-\u9fff]',text))
def facts(text):
    w=words(text)
    grams=ngrams(w,5)
    k,a=lookup().get(tuple(w),(None,None))
    return dict(word_count=len(w),framed=framed(text),exact=k if a==text else None,
        normalized_source=k,copy5=round(len(grams&index(5))/max(1,len(grams)),4),
        long_copy=bool(ngrams(w,9)&index(9)),repeated=len(w)>=12 and len(grams)<len(w)-4,
        complete=bool(text) and text[-1] in '.!?。')
def quality(scores):
    a,b,c,d,e=[scores[k]/4 for k in FIELDS]
    return .29*a+.26*b+.24*c+.11*d+.10*e
def reward(scores,text):
    info=facts(text)
    score=quality(scores)
    if min(scores['judgment'],scores['relevance'])<=1: score=min(.25,score)
    if scores['voice']<=1:score=min(.45,score)
    if info['framed'] or not text:return 0.
    if info['repeated']:score-=.24
    if info['long_copy'] or info['normalized_source']:score-=.28
    if not info['complete'] or not 8<=info['word_count']<=86: score-=.2
    return max(0.,score)
