"""Build the public figures from the same pinned Hub runs as the Space.

Use --hub --check in a fresh checkout. No weights or credentials required.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
from urllib.request import urlopen

SITE = Path(__file__).resolve().parents[1] / 'release' / 'space'
MODEL = json.loads((SITE / 'edition.json').read_text())
DATA = '531d59579b6c14ee707c315dcafcf52771039abc'
MODELS = ('sft2', 'abstract2', 'grpo2')
FIELDS = ('relevance', 'judgment', 'voice', 'directness', 'originality', 'transfer', 'distinction')
REPORT = 'suite/reports/voice/'
SOURCES = {
    'model': ('persona-grpo', f"{MODEL['repo']}/resolve/{MODEL['revision']}"),
    'data': ('persona-data', f'datasets/karthiksing05/art-of-war-persona/resolve/{DATA}')
}

def read(source, name, hub):
    directory, url = SOURCES[source]
    if hub:
        with urlopen(f'https://huggingface.co/{url}/{name}', timeout=45) as f:
            text = f.read().decode()
    else:
        text = (SITE.parent / directory / name).read_text()
    if name.endswith('.jsonl'):
        return [json.loads(line) for line in text.splitlines()]
    return json.loads(text)

def build(hub):
    curves = {}
    for name, count in [('sft2',704), ('abstract2',172), ('grpo1',94), ('grpo2',76)]:
        rows = read('model', f'checkpoints/{name}/history.json', hub)
        supervised = name in ('sft2', 'abstract2')
        assert len(rows) == count
        # The two GRPO updates in each batch share a step number.
        for i, row in enumerate(rows):
            assert row['step'] == (i if supervised else i//2)+1
            assert row['update'] == (0 if supervised else i%2)
            assert row['epoch'] == (1 + int(supervised and i >= count//2))
        keys = ['loss'] if supervised else ['kl', 'clip_fraction']
        curves[name] = {k: [round(row[k], 8) for row in rows] for k in keys}

    validation = []
    for name in ('base', 'sft1', 'sft2'):
        results = read('data', REPORT + name + '-validation.json', hub)
        assert (results['guided']['n'], results['plain']['n']) == (64, 24)
        validation.append([results[k]['strong'] for k in ('guided','plain')])
        if name == 'base':
            assert results['plain']['truncated'] == 24
    assert validation == [[38,0], [33,9], [25,11]]

    # Match the same questions across prompt conditions and checkpoints.
    grades = {k: [] for k in ('all','matched','plain','patience')}
    reference = None
    example = []
    for name in MODELS:
        rows = read('data', REPORT + name + '-test.jsonl', hub)
        guided, plain = ({x['group']:x for x in rows if x['condition']==k}
                         for k in ('guided','plain'))
        assert (len(guided), len(plain), len(rows)) == (104,64,168)
        assert all(guided[k]['question'] == row['question'] for k,row in plain.items())
        questions = {k:r['question'] for k,r in guided.items()}, set(plain)
        if reference is None:
            reference = questions
        assert reference == questions
        cases = {'all': list(guided.values()), 'matched': [guided[k] for k in plain],
                 'plain': list(plain.values()), 'patience': [guided['new-58793ceda9a45582']]}
        case_row = cases['patience'][0]
        if not example:
            example.append(case_row['question'])
        example.append(case_row['response'])
        for case, sample in cases.items():
            assert all(0 <= r[k] <= 4 for r in sample for k in FIELDS)
            grades[case].append([round(mean(r[k] for r in sample), 2) for k in FIELDS])

    pool = read('data','scores/voice_policy2_roll2.jsonl', hub)
    grades_by_id = {x['id']:x for x in read('data','scores/voice_policy2_roll2_scores.jsonl', hub)}
    group = [r for r in pool if r['group'] == 'f46c586baf18cfd5']
    assert len(group) == 4 and len({r['question'] for r in group}) == 1
    answers = []
    for r in sorted(group, key=lambda r:r['id']):
        score = grades_by_id[r['id']]
        assert sha256(r['response'].encode()).hexdigest()[:16] == score['response_hash']
        assert not r['truncated'] and 0 <= score['reward'] <= 1
        answers.append([r['response'], score['reward']])
    return dict(curves=curves, validation=validation, criteria=FIELDS, grades=grades, example=example,
                rollout=dict(question=group[0]['question'], answers=answers))

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--hub', action='store_true', help='Read public Hub files instead of local release copies')
    p.add_argument('--check', action='store_true', help='Verify the site file without writing it')
    args = p.parse_args()
    output = SITE / 'figures.json'
    text = json.dumps(build(args.hub), ensure_ascii=False, allow_nan=False, separators=(',',':')) + '\n'
    if args.check:
        assert output.read_text() == text, 'Stale figures.json'
    else:
        output.write_text(text)
    print('Verified 1,046 updates, 3 validation checkpoints, 504 test replies and 4 GRPO rewards.')
