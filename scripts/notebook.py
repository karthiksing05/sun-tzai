from pathlib import Path
import json,sys
def build(repo,output,revision):
    cells=[]
    def add(kind,source):
        item=dict(cell_type=kind,metadata={},source=source.strip().splitlines(keepends=True))
        if kind=='code':item.update(execution_count=None,outputs=[])
        cells.append(item)
    add('markdown',"""# The Art of War · One question, one passage

Ask for perspective on a decision, a disagreement or a habit. The adapted Gemma 4 E4B selects a passage from Lionel Giles's translation and replies in the words of that passage alone.

Use a **GPU runtime** in Google Colab. The first run downloads model weights and builds the search index. No account token is needed for the public files. This is a literary tool for low-stakes reflection. Historical metaphors can be severe. Avoid using it for urgent or professional decisions.""")
    add('code',"""%pip -q install transformers==5.24.1 peft==0.22.0 accelerate==1.16.0 bitsandbytes==0.51.0 huggingface_hub==1.33.0""")
    add('code',f"""from huggingface_hub import snapshot_download
import os, sys, torch
from pathlib import Path
assert torch.cuda.is_available(), 'Choose Runtime > Change runtime type > GPU.'
suite = Path(snapshot_download('karthiksing05/art-of-war-giles', repo_type='dataset',
    revision='{revision}', allow_patterns=['suite/code/*.py', 'suite/data/train.jsonl',
    'suite/data/themes.txt', 'suite/data/verses.json'])) / 'suite'
os.chdir(suite)
sys.path.insert(0, str(suite / 'code'))
from demo import VerseAdvisor
advisor = VerseAdvisor('{repo}')""")
    add('markdown',"""## Ask a question

Edit the question and run this cell again. The search index stays in memory. The answer is the entire model-facing result. No citation is appended.""")
    add('code',"""question = "My friend and I keep arguing about the same thing. Should I push harder?" # @param {type:"string"}
print(advisor(question))""")
    add('markdown',"""## Other questions to try

- I'm tempted to quit because I keep making mistakes. What should I do?
- How can I lead a team without doing everybody's work myself?
- Should I give an angry reply now or wait?
- What if my old way of doing things has stopped working?

[Dataset, attribution and evaluation](https://huggingface.co/datasets/karthiksing05/art-of-war-giles) · [Adapter](https://huggingface.co/"""+repo+")")
    ipynb=dict(nbformat=4,nbformat_minor=0,cells=cells,metadata=dict(accelerator='GPU',kernelspec=dict(display_name='Python 3',language='python',name='python3')))
    Path(output).write_text(json.dumps(ipynb,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':build(*sys.argv[1:])
