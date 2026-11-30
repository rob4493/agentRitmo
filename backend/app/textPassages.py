"""Deterministic English-email passage boundaries with exact source spans.

Offsets are Python Unicode character indices; this is not semantic parsing.
"""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class PassageEvidence:
    passageText: str
    startOffset: int
    endOffset: int

sentenceStarters={'i','we','you','they','he','she','it','this','that','these','those','the','our','your','please','then','next','however','thanks','thank','do','does','can','could','will','would','also','otherwise','finally'}
titles={'dr.','mr.','mrs.','ms.','prof.','sr.','jr.'}
continuingAbbreviations={'approx.','e.g.','i.e.','vs.','fig.','no.','dept.','est.','incl.','excl.','a.k.a.','ph.d.'}
contextualAbbreviations={'a.m.','p.m.','etc.','inc.','ltd.','u.s.','u.k.'}
timeContinuations={'monday','tuesday','wednesday','thursday','friday','saturday','sunday','january','february','march','april','may','june','july','august','september','october','november','december','utc','gmt','est','edt','cst','cdt','mst','mdt','pst','pdt','et','ct','mt','pt','eastern','central','mountain','pacific'}
closingPunctuation='\"\'”’»)]}'
listMarker=re.compile(r'^\s*(?:\d+(?:\.\d+)*[.)]|\(\d+\)|[A-Za-z][.)]|\([A-Za-z]\)|[-*+•‣–—])\s+')
standaloneLine=re.compile(r'^(?:subject\s*:|(?:hi|hello|dear|hey)\b|(?:thanks(?: again)?|thank you|best(?: regards)?|kind regards|regards|sincerely)[,!]?$)',re.I)


def sentenceBoundary(left: str, right: str) -> bool:
    core=left.rstrip(closingPunctuation)
    if not core or core[-1] not in '.!?…。！？':return False
    nextWord=re.match(r'[\"\'“‘(\[]*([A-Za-z]+)',right)
    word=nextWord.group(1) if nextWord else ''
    # Quoted sentence followed by a lowercase reporting clause stays together.
    if core!=left and word and word[0].islower():return False
    if core.endswith(('...','…')):return bool(word and word[0].isupper())
    if core[-1]!='.':return True
    line=core.rsplit('\n',1)[-1].strip()
    if re.fullmatch(r'(?:\d+(?:\.\d+)*|[A-Za-z])\.',line):return False
    match=re.search(r'([A-Za-z]+(?:\.[A-Za-z]+)*\.)$',core)
    token=match.group(1).lower() if match else ''
    if token in titles|continuingAbbreviations|contextualAbbreviations:
        # Context, rather than the abbreviation alone, permits a new sentence.
        if word and word[0].isupper() and word.lower() in sentenceStarters:return True
        if token in {'etc.','inc.','ltd.'} and word and word[0].isupper():return True
        if token in {'a.m.','p.m.'} and word and word[0].isupper() and word.lower() not in timeContinuations:return True
        return False
    # Initials in names should not strand the initial as a sentence.
    if match and len(token)==2 and token[0].isalpha() and word and word[0].isupper():return False
    return True


def splitPassagesWithOffsets(text: str) -> list[PassageEvidence]:
    passages=[]
    start=0
    def append(end):
        nonlocal start
        begin=start
        while begin<end and text[begin].isspace():begin+=1
        while end>begin and text[end-1].isspace():end-=1
        if begin<end:passages.append(PassageEvidence(text[begin:end],begin,end))
    for gap in re.finditer(r'\s+',text):
        left=text[start:gap.start()]
        if not left.strip():continue
        right=text[gap.end():]
        if not right:continue
        line=left.rsplit('\n',1)[-1].strip()
        nextLine=right.splitlines()[0]
        newlines=gap.group().count('\n')
        hardBreak=newlines>=2 or bool(newlines and (
            listMarker.match(nextLine)
            or standaloneLine.match(line) or standaloneLine.match(nextLine)
            or line.endswith(':')))
        if hardBreak or sentenceBoundary(left,right):
            append(gap.start());start=gap.end()
    append(len(text))
    return passages


def splitPassages(text: str) -> list[str]:
    """Compatibility wrapper: never normalize or reconstruct source wording."""
    return [passage.passageText for passage in splitPassagesWithOffsets(text)]
