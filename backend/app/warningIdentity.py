"""Private warning identity: exact evidence, not a semantic equivalence service."""
from dataclasses import dataclass
import re
from .sourceInformation import recognizeSourceInformation
from .numericalTiming import recognizeNumericalTiming,isTiming


def uniqueOccurrence(text,excerpt):
    if not excerpt:return None
    first=text.find(excerpt)
    if first<0 or text.find(excerpt,first+1)>=0:return None
    return (first,first+len(excerpt))

@dataclass(frozen=True)
class WarningRecord:
    finding: object
    sourceOccurrence: tuple|None
    outputOccurrence: tuple|None
    issueKey: str|None=None

class WarningAccumulator:
    def __init__(self,original,adapted,allowNumericEquivalence=False):
        self.original=original;self.adapted=adapted;self.records=[]
        self.allowNumericEquivalence=allowNumericEquivalence
    def record(self,finding,sourceOccurrence=None,outputOccurrence=None,issueKey=None):
        def position(text,excerpt,known):
            if known is not None:
                begin,end=known
                return known if excerpt and 0<=begin<end<=len(text) and text[begin:end]==excerpt else None
            return uniqueOccurrence(text,excerpt)
        return WarningRecord(finding,position(self.original,finding.sourceEvidence,sourceOccurrence),position(self.adapted,finding.generatedText,outputOccurrence),issueKey)
    def equivalent(self,left,right):
        a=left.finding;b=right.finding
        if a.severity!=b.severity or a.reviewMethod!=b.reviewMethod:return False
        samePair=(left.sourceOccurrence is not None and left.outputOccurrence is not None and left.sourceOccurrence==right.sourceOccurrence and left.outputOccurrence==right.outputOccurrence)
        unarySeverity=(a.category==b.category=='addedSeverity' and not a.sourceEvidence and not b.sourceEvidence and left.outputOccurrence is not None and left.outputOccurrence==right.outputOccurrence)
        if not samePair and not unarySeverity:return False
        if a.category==b.category:
            if samePair:
                for text in (a.sourceEvidence,a.generatedText):
                    if a.category in {'numericalChange','quantityChanged','timingChanged','deadlineChange'}:
                        markers=recognizeNumericalTiming(text)
                        relevant=[item for item in markers if isTiming(item)==(a.category in {'timingChanged','deadlineChange'})]
                        # Full-passage evidence can contain independent marker
                        # changes. A shared quote is not a unique issue identity.
                        if len(relevant)>1:return False
                    actions=[item for item in recognizeSourceInformation(text) if item.kind=='action']
                    conditions=re.findall(r'\b(?:if|unless|provided that|subject to)\b',text,re.I)
                    if len(actions)>1 or len(conditions)>1:return False
            if left.issueKey is not None and right.issueKey is not None:return left.issueKey==right.issueKey
            return a.model_dump()==b.model_dump()
        pair={a.category,b.category}
        if pair=={'numericalChange','quantityChanged'}:
            # Only explicitly allowed digit-only comparisons may share this identity.
            return self.allowNumericEquivalence and bool(re.fullmatch(r'\d+(?:[.,]\d+)*',a.sourceEvidence)) and bool(re.fullmatch(r'\d+(?:[.,]\d+)*',a.generatedText))
        if pair=={'qualificationChanged','conditionChanged'}:
            conditions=re.findall(r'\b(?:if|unless|provided that|subject to)\b',a.sourceEvidence,re.I)
            outputConditions=re.findall(r'\b(?:if|unless|provided that|subject to)\b',a.generatedText,re.I)
            actions=[item for item in recognizeSourceInformation(a.sourceEvidence) if item.kind=='action']
            return len(conditions)==1 and not outputConditions and len(actions)<=1 and not re.search(r'\b(?:no|not|never|cannot)\b',a.sourceEvidence,re.I)
        if pair=={'unsupportedCommitment','commitmentStrengthChanged'}:
            source=[item for item in recognizeSourceInformation(a.sourceEvidence) if item.kind=='action']
            output=[item for item in recognizeSourceInformation(a.generatedText) if item.kind=='action']
            return len(source)==len(output)==1 and source[0].value in {'plannedAction','intention','capability','conditionalOffer'} and output[0].value=='firmCommitment' and output[0].polarity=='positive'
        if 'decisionStatusChanged' in pair and pair & {'statusChanged','uncertaintyChanged'}:
            allowed={'resolved','unresolved','confirmed','approved','pending','completed','final','preliminary','estimated','proposed','unconfirmed'}
            def cues(text):return {(item.value,item.polarity) for item in recognizeSourceInformation(text) if item.kind in {'status','qualification'} and item.value in allowed}
            source=cues(a.sourceEvidence);output=cues(a.generatedText)
            return len(source)==len(output)==1 and source!=output
        return False
    def add(self,finding,sourceOccurrence=None,outputOccurrence=None,issueKey=None):
        candidate=self.record(finding,sourceOccurrence,outputOccurrence,issueKey)
        if any(self.equivalent(previous,candidate) for previous in self.records):return False
        self.records.append(candidate);return True


def deduplicateFindings(original,adapted,findings):
    """Retain ambiguous/missing references and original stable warning order."""
    accumulator=WarningAccumulator(original,adapted)
    return [finding for finding in findings if accumulator.add(finding)]
