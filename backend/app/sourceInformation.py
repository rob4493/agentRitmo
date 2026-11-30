"""Internal, clause-local source cues; not a semantic parser or public schema."""
from dataclasses import dataclass
import re
from .textPassages import splitPassagesWithOffsets

@dataclass(frozen=True)
class SourceInformation:
    kind: str
    value: str
    polarity: str
    sourcePassage: str
    startOffset: int
    endOffset: int

clauseBoundary=re.compile(r';\s*|\s+\b(?:but|whereas|while)\s+|\s+and\s+(?=(?:i|we|you|he|she|they|the\s+\w+)\b)',re.I)
negatedPrefix=re.compile(r"(?:\bnot|\bnever|\bno|n['’]t)(?:\s+(?:been|yet|fully|completely|currently|already|actually|\w+ly)){0,4}\s*$",re.I)
uncertainClause=re.compile(r'\b(?:may|might|could|if|unless|whether|unclear|unknown|uncertain|believe|think|suspect|hope|expect|expected|apparently|possibly|perhaps|seems?)\b|subject to|provided that',re.I)
statusWords={'resolved':'resolved','fixed':'resolved','corrected':'resolved','unresolved':'unresolved','confirmed':'confirmed','approved':'approved','granted':'approved','pending':'pending','completed':'completed','final':'final','improved':'improved','delivered':'completed','achieved':'completed','deployed':'completed'}
qualificationPatterns={
    'estimated':r'\bestimat(?:ed|e)\b',
    'approximate':r'\bapprox(?:imately)?\b\.?|\babout\s+(?:[$€£]\s*)?\d',
    'preliminary':r'\bpreliminary\b',
    'proposed':r'\bproposed\b',
    'tentative':r'\btentative\b',
    'unconfirmed':r'\bunconfirmed\b',
    'pending':r'\bpending\b',
    'conditional':r'\b(?:if|unless)\b|provided that|subject to',
    'unknown':r'\bunknown\b|not known',
}


def recognizeSourceInformation(text: str, baseOffset: int = 0) -> list[SourceInformation]:
    """Return exact cue clauses; baseOffset embeds a source slice in its original."""
    records=[]
    for passage in splitPassagesWithOffsets(text):
        boundaries=[(match.start(),match.end()) for match in clauseBoundary.finditer(passage.passageText)]
        starts=[0]+[end for _,end in boundaries]
        ends=[start for start,_ in boundaries]+[len(passage.passageText)]
        for begin,end in zip(starts,ends):
            raw=passage.passageText[begin:end];clause=raw.strip()
            if not clause:continue
            start=baseOffset+passage.startOffset+begin+len(raw)-len(raw.lstrip())
            finish=start+len(clause)
            def add(kind,value,polarity):
                item=SourceInformation(kind,value,polarity,clause,start,finish)
                if item not in records:records.append(item)
            for match in re.finditer(r'\b(?:'+ '|'.join(statusWords)+r')\b',clause,re.I):
                prefix=clause[:match.start()]
                negative=bool(negatedPrefix.search(prefix))
                ambiguous=clause.rstrip().endswith('?') or bool(uncertainClause.search(clause)) or bool(re.search(r'\bnot\s+only\b',prefix,re.I))
                assertion=bool(re.search(r'\b(?:is|are|was|were|been|has|have|remains?)\b',prefix,re.I)) or bool(re.search(r'\b(?:i|we|they)\s*$',prefix,re.I))
                if statusWords[match.group().lower()] in {'improved','completed'} and prefix.strip() and not clause[match.end():].strip(' .!'):
                    assertion=True  # Explicit short predicates such as 'Notifications improved.'
                polarity='uncertain' if ambiguous or not (assertion or negative or match.group().lower()=='unresolved') else 'negative' if negative else 'positive'
                add('status',statusWords[match.group().lower()],polarity)
            for value,pattern in qualificationPatterns.items():
                match=re.search(pattern,clause,re.I)
                if match:add('qualification',value,'negative' if negatedPrefix.search(clause[:match.start()]) else 'positive')
            # Only explicit grammatical cues are recognized. Compound actions that
            # share a subject/condition are retained as one clause, not atomized.
            conditional=bool(re.search(qualificationPatterns['conditional'],clause,re.I)) or bool(re.match(r'\s*(?:if|unless|provided that|subject to)\b',passage.passageText,re.I))
            if re.search(r"\b(?:do\s+not|don['’]t|must\s+not|will\s+not|cannot|can['’]t)\s+\w+",clause,re.I):
                add('action','prohibitedAction','negative')
            elif re.search(r"\b(?:i|we)(?:['’]m|['’]re|\s+am|\s+are)?\s+(?:plan(?:ning)?|intend(?:ing)?)\s+to\b",clause,re.I):
                add('action','intention' if re.search(r'\bintend(?:ing)?\b',clause,re.I) else 'plannedAction','uncertain' if conditional else 'positive')
            elif re.search(r"\b(?:i|we|you|he|she|they)\s+(?:can|could|am able to|are able to)\s+\w+",clause,re.I):
                add('action','conditionalOffer' if conditional else 'capability','uncertain' if conditional or re.search(r'\bcould\b',clause,re.I) else 'positive')
            elif re.search(r"\b(?:i|we|you|he|she|they)\s+(?:must|need to|have to|are required to)\s+\w+",clause,re.I):
                add('action','obligation','uncertain' if conditional else 'positive')
            elif re.search(r"\b(?:i|we)\s+(?:will|shall|promise|commit|guarantee)\b|\b(?:i|we)['’]ll\b",clause,re.I):
                add('action','firmCommitment','uncertain' if conditional else 'positive')
            elif re.search(r"\b(?:i|we|they)\s+(?:(?:have|had)\s+(?:not\s+|never\s+|already\s+)?|(?:haven|hadn)['’]t\s+)(?:sent|reviewed|approved|booked|completed|scheduled|delivered|agreed|confirmed)\b",clause,re.I):
                add('action','completedAction','negative' if re.search(r"\b(?:not|never)\b|n['’]t",clause,re.I) else 'positive')
            elif re.search(r'\bplease\s+\w+|\b(?:can|could)\s+you\s+\w+',clause,re.I):
                add('action','requestedAction','positive')
    return records
