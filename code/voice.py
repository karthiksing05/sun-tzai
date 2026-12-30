"""The model's only answer surface is a contiguous span of the translation."""
import re
import unicodedata

LEADS=('Sun Tzŭ said: ', 'Hence the saying: ', 'The Book of Army Management says: ')
def has_frame(text):
    folded=''.join(x for x in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(x))
    return bool(re.search(r"\bsun\s*(?:tzu|zi|tsu)\b|\bi (?:would|should) (?:say|answer)\b|\bas (?:a|an) (?:language model|ai)\b",folded)
                or re.match(r'''^\s*(?:["“‘]|here (?:is|are)|according to|the saying is|the passage you|as sun|in the 1910|i (?:can.t|cannot)|the original text|(?:the )?art of war\b.*?chapter|chapter [ivx0-9]+\b|[a-h][.)]\s|hence the saying:)''',folded))

def verse(section,source):
    text=source.strip()
    for lead in LEADS: text=text.removeprefix(lead)
    if section=='11.18' and 'I should say: “' in text:
        text=text.split('I should say: “',1)[1].removesuffix('”')
    if section=='11.30' and 'I should answer, Yes. ' in text:
        text=text.split('I should answer, Yes. ',1)[1]
    if '(2)' not in text or not text.startswith('(1)'):
        text=re.sub(r'^\(\d+\)\s+','',text)
    assert text and text in source and not has_frame(text), (section,text)
    return text
