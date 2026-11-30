from .contentReview import relatedPassage
from .emailSchemas import AnalysisResult, ChangeExplanation
from .factExtractor import extractFacts
import re


def paragraphChanges(originalDraft: str, improvedDraft: str) -> list[ChangeExplanation]:
    """Legacy contract adapter for exact, word-preserving paragraph separation.

    No offsets cross the API: Python code-point slices remain exact quotations,
    while frontend educational offsets are computed in native JS UTF-16.
    """
    normalize=lambda text:re.sub(r'\s+',' ',text.strip())
    if originalDraft==improvedDraft or normalize(originalDraft)!=normalize(improvedDraft):return []
    def paragraphs(text):
        return [(match.group().strip(),match.start()+len(match.group())-len(match.group().lstrip()),match.end()-len(match.group())+len(match.group().rstrip())) for match in re.finditer(r'\S[\s\S]*?(?=\r?\n[ \t]*\r?\n|\Z)',text)]
    source=paragraphs(originalDraft);output=paragraphs(improvedDraft);changes=[]
    for text,start,end in source[:40]:
        if len(text)>400 or originalDraft.count(text)!=1:continue
        found=False
        for first in range(min(40,len(output))):
            for last in range(first+1,min(40,len(output))):
                replacement=improvedDraft[output[first][1]:output[last][2]]
                if len(replacement)>400:break
                if normalize(text)==normalize(replacement) and improvedDraft.count(replacement)==1:
                    changes.append(ChangeExplanation(whatChanged='Existing text was separated into paragraphs.',whyHelpful='The word sequence is unchanged and paragraph breaks were added. This may make the text easier to scan; review the connections between statements.',sourceEvidence=text,generatedEvidence=replacement))
                    found=True;break
            if found:break
        if len(changes)==3:break
    return changes

def explainChanges(originalDraft: str, improvedDraft: str, analysis: AnalysisResult) -> list[ChangeExplanation]:
    changes = paragraphChanges(originalDraft,improvedDraft)
    candidates = [fact.sourcePassage for fact in extractFacts(improvedDraft).facts]
    # Explain a few observable high-impact differences, never the model's hidden reasoning.
    for fact in analysis.facts:
        if len(changes) >= 4:
            break
        if fact.sourcePassage not in improvedDraft and set(fact.categories) & {"accessibility", "risk", "importantLimitation", "unresolvedIssue", "requestedAction"}:
            match = relatedPassage(fact.sourcePassage, candidates)
            changes.append(ChangeExplanation(whatChanged="A decision-relevant passage was reworded or has no close match.", whyHelpful="Compare the wording and its source context. A changed or missing passage is a review concern, not evidence of a communication benefit.", sourceEvidence=fact.sourcePassage, generatedEvidence=match))
    return changes
