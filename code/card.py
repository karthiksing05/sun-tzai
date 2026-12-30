"""Prepare a Hub dataset from explicit files only."""
import json, shutil
from pathlib import Path
p=Path('release/dataset')
(p/'corpus').mkdir(exist_ok=True,parents=True)
(p/'code').mkdir(exist_ok=True)
rows=json.loads(Path('data/verses.json').read_text())
(p/'corpus'/'giles.jsonl').write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in rows))
shutil.copyfile('code/source.py',p/'code'/'source.py')
shutil.copyfile('code/voice.py',p/'code'/'voice.py')
(p/'README.md').write_text('''---
language:
- en
pretty_name: The Art of War · Giles passages and life advice
configs:
- config_name: corpus
  default: true
  data_files:
  - split: train
    path: corpus/giles.jsonl
tags:
- literature
- sun-tzu
- quotation
---
# The Art of War · Giles passages and life advice

This first release contains the complete indexed text for an experiment in quotation-grounded advice.
It contains **383 distinct paragraphs from all 13 chapters**, covering 385 numbered sections.
Two combined paragraphs retain both numbers, 1.5–6 and 2.13–14. Chapter titles follow the text.
The corpus split is a reference table. Question pairs are distributed separately.

## Provenance

Sun Tzŭ, *The Art of War*, translated by Lionel Giles (1910).
The [unannotated edition](https://www.gutenberg.org/ebooks/17405) is the text source.
The parser removes emphasis delimiters, joins whitespace and stores section numbers separately.
The answer view removes stand-alone list labels, speaker attributions and introductory frames from 28 paragraphs. Each answer is an unchanged, contiguous span of the source. The unabridged reference is preserved in the provenance directory. See `code/source.py` for the input digest
and full numbering checks. The source edition is public domain in the United States.

## Reading a row

`section` is the chapter and paragraph identifier, `chapter` is numeric, `title` names the chapter
and `answer` is the passage without external framing. Some paragraphs continue an argument from earlier sections.
The reference corpus includes violent and coercive historical material. A historical passage can be a
poor response to a modern dilemma. Suitability for everyday advice needs independent evaluation.

```python
from datasets import load_dataset
verses = load_dataset("karthiksing05/art-of-war-giles", "corpus", split="train")
assert len(verses) == 383
```
''')
