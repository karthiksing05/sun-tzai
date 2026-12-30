"""Both prompts and every learned completion use passage text, never option IDs."""
import random
from prepare import corpus
from voice import has_frame

STUDENT='google/gemma-4-E4B-it'
REVISION='4ecc2ba63bcac23ba4a767fc87025b1450f84c9c'
DIRECT=('Give one passage from the 1910 Giles translation of The Art of War that answers the question. '
        'Speak directly in the words of the passage alone. No attribution, introduction, roleplay, '
        'quotation marks, citation or explanation.')
SELECT=('Choose the passage that best answers the question as peaceful life advice. '
        'Reply with its exact text alone. No attribution, introduction, roleplay, quotation marks, '
        'citation or explanation.')
def messages(q,src=None,*,bare=False):
    if bare:
        content=q['question']
    elif src is None:
        content=DIRECT+'\n\n'+q['question']
    else:
        choices='\n\n'.join(src[s]['answer'] for s in q['candidates'])
        content=SELECT+'\n\n'+choices+'\n\n'+q['question']
    return [{'role':'user','content':content}]

def prompt(tok,q,src=None,*,bare=False):
    ids=tok.apply_chat_template(messages(q,src,bare=bare),enable_thinking=False,tokenize=True,add_generation_prompt=True,return_dict=False)
    if isinstance(ids,dict) or hasattr(ids,'input_ids'): ids=ids['input_ids']
    return list(ids)

def answer_ids(tok,s):
    if has_frame(s): raise ValueError('Attributed or framed answer')
    end=tok.convert_tokens_to_ids('<turn|>')
    assert end is not None and end!=tok.unk_token_id
    return list(tok.encode(s,add_special_tokens=False))+[end]

def branches(paths):
    """Visit precisely the points where a constrained next token changes the final passage."""
    if len({tuple(p) for p in paths})!=len(paths): raise ValueError('Non-unique passages')
    def walk(indices,depth):
        while True:
            groups={}
            for i in indices: groups.setdefault(paths[i][depth],[]).append(i)
            if len(groups)>1: break
            depth+=1
        yield paths[indices[0]][:depth],list(groups),list(groups.values())
        for part in groups.values():
            if len(part)>1: yield from walk(part,depth+1)
    if len(paths)>1: yield from walk(list(range(len(paths))),0)

def actions(tok,q,src):
    return [answer_ids(tok,src[k]['answer']) for k in q['candidates']]

def sft_examples(tok,questions,src,seed=42):
    examples=[]
    for q in questions:
        assert q['answer']==src[q['section']]['answer']
        y=answer_ids(tok,q['answer'])
        examples.append((prompt(tok,q,bare=True),y))
        for context in (None,src):
            examples.append((prompt(tok,q,context),y))
    random.Random(seed).shuffle(examples)
    return examples

def group_rewards(questions,ratings):
    scores={(r['id'],r['section']):r['score'] for r in ratings}
    return [[scores[q['id'],s]/4 for s in q['candidates']] for q in questions]
