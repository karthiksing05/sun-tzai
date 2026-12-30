"""A verse-only interface. Attribution and diagnostic output stay outside the reply."""
import argparse
from prepare import digest,corpus,rows
from theme_search import search
import random

def ask(q,adapter,quant=False):
    import torch
    from train import load_student,policy
    from policy import prompt,actions
    src=corpus()
    item={'id':'u-'+digest(q),'question':q,'kind':'life'}
    item['candidates']=search([item],rows('train'),'cpu')[0]
    random.Random(digest(item['id']+'-order')).shuffle(item['candidates'])
    model,tok=load_student('eval',adapter,quant)
    with torch.inference_mode():
        lp=policy(model,prompt(tok,item,src),actions(tok,item,src))
        return src[item['candidates'][lp.argmax().item()]]['answer']
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('question')
    p.add_argument('--adapter',required=True)
    p.add_argument('--quant',action='store_true')
    args=p.parse_args()
    print(ask(args.question,args.adapter,args.quant))
