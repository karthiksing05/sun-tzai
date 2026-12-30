from pathlib import Path
import json,sys
def build(repo,output,revision,transfer=False,calibrated=False):
    cells=[]
    def add(kind,source):
        item=dict(cell_type=kind,metadata={},source=source.strip().splitlines(keepends=True))
        if kind=='code':item.update(execution_count=None,outputs=[])
        cells.append(item)
    add('markdown',"""# The Art of When

Ask about a decision, an argument or a change of course. This adapted Gemma 4 E4B writes a fresh response. The writing is a modern imitation of the English style of *The Art of War*. It can also reproduce passages. Do not attribute a generated response to Sun Tzu.

Choose a **GPU runtime** in Colab. The first run downloads the base and adapter. No private token or external inference service is required. Use for everyday reflection only.""")
    add('code',"""%pip -q install transformers==5.24.1 peft==0.22.0 accelerate==1.16.0 bitsandbytes==0.51.0 huggingface_hub==1.33.0""")
    add('code',f"""from huggingface_hub import snapshot_download
import os, sys, torch
from pathlib import Path
assert torch.cuda.is_available(), 'Select a GPU under Runtime → Change runtime type.'
suite = Path(snapshot_download('karthiksing05/art-of-war-persona', repo_type='dataset',
    revision='{revision}', allow_patterns=['suite/code/*.py','suite/persona/*.py'])) / 'suite'
os.chdir(suite)
sys.path.insert(0, str(suite / 'persona'))
from infer import Advisor
ask = Advisor('{repo}', transfer={transfer}, calibrated={calibrated})""")
    add('markdown',"""## What decision are you facing?

Edit the question and run the cell. You can ask again without reloading the model.""")
    add('code',"""question = "Someone repeated my idea in a meeting and got the credit. How should I handle it?" # @param {type:"string"}
print(ask(question))""")
    add('markdown',"""## Other questions to try

- I have a different plan every week. How do I pick one and stick with it?
- I want to be generous without being taken for granted. What should I do?
- My friend and I are both waiting for the other to apologize. Should I go first?

The model generates the answer directly from your question with a short style instruction. No book or examples are loaded at inference. It retries a malformed answer up to three times. [GitHub](https://github.com/karthiksing05/the-art-of-when) · [Space](https://huggingface.co/spaces/karthiksing05/the-art-of-when) · [Data and training](https://huggingface.co/datasets/karthiksing05/art-of-war-persona) · [Model](https://huggingface.co/"""+repo+")")
    bundle=dict(nbformat=4,nbformat_minor=0,cells=cells,metadata=dict(accelerator='GPU',kernelspec=dict(display_name='Python 3',language='python',name='python3')))
    Path(output).write_text(json.dumps(bundle,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':build(*sys.argv[1:])
