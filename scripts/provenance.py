from pathlib import Path
import sys,html,shutil,json
sys.path.insert(0,'code')
from prepare import rows,corpus
from voice import has_frame
p=Path('release/dataset')
for f in ['editorial.jsonl','community.jsonl','pilot_challenge.jsonl','verses.json']:
    shutil.copyfile('data/'+f,p/'suite'/'data'/f)
shutil.copyfile('OASST-LICENSE.txt',p/'OASST-LICENSE.txt')
raw=json.loads(Path('data/giles_original.json').read_text())
for r in raw:r['source_text']=r.pop('answer')
(p/'provenance/giles_original.json').write_text(json.dumps(raw,ensure_ascii=False,indent=2)+'\n')
header="""# Community question credits

The question title or prompt was taken from an answered public thread. We paired it with new candidate replies from the public-domain Giles translation. Some prompts were shortened or reframed as everyday decisions, as marked below. We omit original replies. The original authors have not endorsed these changes. The [machine-readable credits](suite/data/community.jsonl) preserve the originals, stable IDs and modifications.

Stack Exchange prompts and adaptations are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). OpenAssistant prompts come from the [OASST1 release](https://huggingface.co/datasets/OpenAssistant/oasst1) under [Apache 2.0](OASST-LICENSE.txt). These source licenses apply to their respective contributions.

| ID | Original question | Author | License | Wording |
|---|---|---|---|---|
"""
def esc(s):
    return html.escape(' '.join(s.split()),quote=False).replace('|','&#124;').replace('[','&#91;').replace(']','&#93;')
records=rows('community')
for q in records:
    assert all(q[k].startswith('https://') for k in ['url','profile','license_url'])
    header+=f"""| {q['id']} | [{esc(q['original_question'])}]({q['url']}) | [{esc(q['author'])}]({q['profile']}) | [{q['license']}]({q['license_url']}) | {'Adapted' if q['adapted'] else 'Original'} |\n"""
(p/'ATTRIBUTION.md').write_text(header)
r=p/'README.md'
text=r.read_text().replace('The reference corpus contains the complete indexed text for an experiment in quotation-grounded advice.', 'The corpus covers the complete work. Advice training focuses on personal decisions and everyday dilemmas, including detailed scenarios. Book study and factual lookup stay out of the advice task.').replace('paragraphs from 299','passages from 299')
text+="""

## Community questions and attribution

The [86 public prompts](suite/data/community.jsonl) include 15 from [OpenAssistant](https://huggingface.co/datasets/OpenAssistant/oasst1) and 71 from Stack Exchange. We kept 38 prompts in their original wording and adapted 48 to emphasize personal choices. The records contain the original prompt and source information. Only the question enters the matching process. The proposed answers come from Giles. See [individual credits and changes](ATTRIBUTION.md), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) for Stack Exchange material and [Apache 2.0](OASST-LICENSE.txt) for OpenAssistant material.

## Output policy

Every intended reply is a contiguous excerpt without speaker attribution, commentary, option labels or roleplay. The [unabridged reference](provenance/giles_original.json) uses a separate `source_text` field. For evaluation the 52 general decision questions replace the earlier situational pilot, retained [here](suite/data/pilot_challenge.jsonl). Scores from the pilot are specific to its questions and prompt.
"""
r.write_text(text)
src=corpus()
for f in ['study/book.jsonl','corpus/giles.jsonl','candidates/life.jsonl']:
    for line in (p/f).read_text().splitlines():
        q=json.loads(line)
        assert q['answer']==src[q['section']]['answer'] and not has_frame(q['answer'])
print('verified source spans and attribution')
