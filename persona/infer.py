"""Plain generative inference. No passage retrieval, shortlist or constrained decoding."""
import sys,os,json,math
from pathlib import Path
import torch
from shared import *
from train import load_student

CADENCE=("Write as a strategist in the spare English of Lionel Giles's Art of War. Give only the counsel, in two or three complete sentences. "
         "Decide which course is wiser in this case. Express it as a rule a reader in an entirely different pursuit could use. "
         "Let the decisive condition and the consequence carry the meaning. Draw a sharp distinction between the two courses. "
         "Vary your opening. Use one apt image if helpful. Avoid modern terms, task instructions, vague poetry, commentary, names and attribution.")

def padded(batch,tok):
    width=max(map(len,batch))
    x=torch.tensor([[tok.pad_token_id]*(width-len(p))+p for p in batch],device='cuda')
    mask=torch.tensor([[0]*(width-len(p))+[1]*len(p) for p in batch],device='cuda')
    return x,mask
def eos(tok):
    return list({i for i in [tok.eos_token_id,tok.convert_tokens_to_ids('<turn|>')] if i is not None and i!=tok.unk_token_id})

@torch.inference_mode()
def generate(model,tok,prompts,sample=False,limit=110):
    x,mask=padded(prompts,tok)
    config=dict(do_sample=True,temperature=1.,top_k=0,top_p=1.,repetition_penalty=1.) if sample else dict(do_sample=False)
    stop=eos(tok)
    y=model.generate(input_ids=x,attention_mask=mask,max_new_tokens=limit,eos_token_id=stop,
                     pad_token_id=tok.pad_token_id,**config)
    out=[]
    for seq in y[:,x.shape[1]:].tolist():
        end=next((j+1 for j,v in enumerate(seq) if v in stop),len(seq))
        seq=seq[:end]
        text=tok.decode(seq,skip_special_tokens=True).strip()
        out.append((text,seq,seq[-1] not in stop))
    return out

class Advisor:
    """Serve generated text only. A failed format check triggers resampling, never a quotation lookup."""
    def __init__(self,adapter,quant=True,transfer=False,calibrated=False):
        self.calibrated=calibrated
        self.transfer=transfer
        self.model,self.tok=load_student('eval',adapter,quant)
    def __call__(self,question):
        if not question.strip(): raise ValueError('Please ask a question.')
        if self.transfer or self.calibrated:
            from principles import GENERAL
            p=self.tok.apply_chat_template([{'role':'system','content':CADENCE if self.calibrated else GENERAL},{'role':'user','content':question.strip()}],
                tokenize=True,enable_thinking=False,add_generation_prompt=True,return_dict=False)
            p=list(p.input_ids if hasattr(p,'input_ids') else p)
        else:
            p=ids(self.tok,question.strip(),True)
        for j in range(4):
            answer,_,cut=generate(self.model,self.tok,[p],sample=j>0,limit=140)[0]
            if answer and not cut and not framed(answer) and not re.search(r'(?i)(?:<.*?>|\b(?:analysis|final|dilemma|principle|thought)\s*[:|]|^\s*["“])',answer):
                return answer
        raise RuntimeError('No clean response was generated.')

def main(label,folder,split,sample=False,quant=True):
    torch.manual_seed(7104+sum(map(ord,label)))
    model,tok=load_student('eval',folder if folder!='base' else None,quant)
    jobs=[]
    if sample:
        assert split in ('roll1','roll2')
        r=rows('voice_rl')
        start=0 if split=='roll1' else len(r)//2
        for q in r[start:start+len(r)//2]:
            for k in range(4):
                jobs.append((dict(id=q['id']+'-'+str(k),group=q['id'],question=q['question'],condition='guided'),True))
    else:
        chosen=rows('voice_'+split)
        for q in chosen:
            jobs.append((dict(q,id=q['id']+'-g',group=q['id'],condition='guided'),True))
        for q in chosen:
            if (split=='validation' and len(jobs)>=len(chosen)+24) or (split=='test' and q['panel'] not in ['general','detailed','review']):continue
            jobs.append((dict(q,id=q['id']+'-p',group=q['id'],condition='plain'),False))
    target=Path('data')/f'voice_{label}_{split}.jsonl'
    done=set()
    if target.exists():
        done={x['id'] for x in rows(target.stem)}
        assert done<={x['id'] for x,_ in jobs}
    jobs=[(x,g) for x,g in jobs if x['id'] not in done]
    batch=int(os.getenv('VOICE_BATCH','32'))
    cursor=0
    with target.open('a') as f:
        while cursor<len(jobs):
            part=jobs[cursor:cursor+batch]
            if sample: torch.manual_seed(int(digest(label+part[0][0]['id']),16)%2147483647)
            prompts=[ids(tok,x['question'],g) for x,g in part]
            try: output=generate(model,tok,prompts,sample)
            except torch.cuda.OutOfMemoryError:
                if batch<=4:raise
                batch//=2
                torch.cuda.empty_cache()
                continue
            for (item,_),(text,tokens,cut) in zip(part,output,strict=True):
                r=dict(item,response=text,truncated=cut,**facts(text))
                if sample:r['token_ids']=tokens
                print(json.dumps(r,ensure_ascii=False),file=f)
            f.flush()
            cursor+=len(part)
            print(label,split,len(done)+cursor,'of',len(done)+len(jobs),flush=True)
if __name__=='__main__':
    label,folder,split=sys.argv[1:4]
    if '--calibrated' in sys.argv:
        import shared
        shared.GUIDE=CADENCE
    elif '--transfer' in sys.argv:
        import shared
        from principles import GENERAL
        shared.GUIDE=GENERAL
    main(label,folder,split,sample=split.startswith('roll'))
