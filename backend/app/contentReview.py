"""Conservative content rules, separate from optional model review. These are not semantic proofs."""
import re
from .emailSchemas import AnalysisResult, Finding
from .factExtractor import extractFacts
from .contextualEvidence import contextualMatch,contextualClauses,ContextEvidence,matchContextEvidence
from .contextualPreservation import reviewContextualStatus,reviewContextualCommitments,reviewContextualConditions,reviewUnsupportedClaims
from .sourceInformation import recognizeSourceInformation

actionPatterns = {
    "discussion": r"\b(?:discuss|discussion|talk|revisit)\b",
    "writtenUpdate": r"\b(?:send|submit|provide|share|write|written)\b",
    "approval": r"\b(?:approve|approval|authorize|authorization)\b",
    "validation": r"\b(?:validate|validation|test|testing|check|review|verify|inspect|examine|assess)\b",
}
unresolvedPattern = r"unresolved|not (?:yet )?(?:resolved|fixed)|still|remain|persist|continue"
barrierPattern = r"\b(?:no|not|lacks?|without|cannot|inaccessible|stairs)\b"
uncertaintyPattern = r"\b(?:may|might|uncertain|unconfirmed|unknown|pending)\b|no confirmed|not confirmed|no .*date"

class PassageMatcher:
    def __init__(self, candidates: list[str]):
        self.candidates = candidates

    def match(self, source: str) -> str:
        # This legacy text-only API may return a repeated quotation, but never
        # establishes which occurrence matched. Structured matching abstains.
        candidates=list(dict.fromkeys(self.candidates))
        index=contextualMatch(source,candidates)
        if index is not None and re.match(r'^[^\n]{1,160}:\n[ \t]*[-*]',candidates[index]):return candidates[index]
        records=[item for text in candidates for item in contextualClauses(text)]
        matched=matchContextEvidence(ContextEvidence(source,None,None,source,None,None),records)
        return matched.passage if matched else ''

def relatedPassage(source: str, candidates: list[str]) -> str:
    return PassageMatcher(candidates).match(source)

def actionKinds(passage: str) -> set[str]:
    # A sender explicitly saying an update is NOT requested does not request that action.
    passage = re.sub(r"(?:a )?written update (?:is )?not (?:requested|required)", "", passage, flags=re.I)
    passage = re.sub(r"\bnot (?:to )?(?:send|submit|provide|share|write)\b[^.;]*", "", passage, flags=re.I)
    return {kind for kind, pattern in actionPatterns.items() if re.search(pattern, passage, re.I)}

def reviewContent(analysis: AnalysisResult, improvedDraft: str) -> list[Finding]:
    findings = []
    # A status header can qualify the following bullet. Keep the contiguous quotation as evidence.
    scoped = [match.group() for match in re.finditer(r"(?m)^[^\n]{1,160}:\n[ \t]*[-*][^\n]+", improvedDraft)]
    candidates = scoped + [fact.sourcePassage for fact in extractFacts(improvedDraft).facts]
    sourceFacts = analysis.facts + [fact for fact in analysis.confirmedContext if fact.evidenceSource == "clarification"]
    outputMatcher = PassageMatcher(candidates)
    def addFinding(category: str, explanation: str, source: str, output: str = ""):
        findings.append(Finding(category=category, severity="warning", explanation=explanation, sourceEvidence=source, generatedText=output))
    for fact in sourceFacts:
        source = fact.description
        # Unclear idioms are not established actions. Review their explicit sender clarification instead.
        if fact.origin == "unknown":
            continue
        output = outputMatcher.match(source)
        categories = set(fact.categories)
        plannedAction=any(item.kind=='action' and item.value in {'plannedAction','intention'} for item in recognizeSourceInformation(source))
        # Internal plan cues can justify an omission review without promoting a
        # plan to the public firm-commitment category or claiming semantic loss.
        if not output and (plannedAction or categories & {"accessibility", "risk", "importantLimitation", "unresolvedIssue", "requestedAction", "commitment", "deadline"}):
            addFinding("criticalOmission", "A decision-relevant passage has no close lexical match. It may be omitted or substantially reworded.", source)
        if "accessibility" in categories and re.search(barrierPattern, source, re.I) and not re.search(barrierPattern, output, re.I):
            addFinding("accessibilityChanged", "An accessibility barrier may have been omitted or reversed.", source, output)
        negativeResult = r"\bmiss(?:ed)?\b|shortfall|fell short|below target|did not meet"
        if re.search(negativeResult, source, re.I) and not re.search(negativeResult, output, re.I):
            addFinding("negativeInformationChanged", "A missed target or shortfall may have been removed or softened.", source, output)
        if "unresolvedIssue" in categories and not re.search(unresolvedPattern, output, re.I):
            addFinding("statusChanged", "An unresolved issue may be missing or represented as resolved.", source, output)
        if "resolvedIssue" in categories and (not re.search(r"\b(?:resolved|fixed|corrected)\b", output, re.I) or re.search(r"unresolved|not (?:yet )?(?:resolved|fixed)", output, re.I)):
            addFinding("statusChanged", "A resolved issue may have changed status or been omitted.", source, output)
        if re.search(r"\bimproved\b", source, re.I) and not re.search(r"\b(?:resolved|fixed)\b", source, re.I) and re.search(r"\b(?:resolved|fixed)\b", output, re.I):
            addFinding("statusChanged", "An improvement may have been strengthened into a resolution claim.", source, output)
        if "uncertainty" in categories and not re.search(uncertaintyPattern, output, re.I):
            addFinding("uncertaintyChanged", "Source uncertainty may have been omitted or converted into certainty.", source, output)
        if "requestedAction" in categories and actionKinds(source) and not actionKinds(source).issubset(actionKinds(output)):
            addFinding("changedAction", "A requested action may be omitted or changed in kind (for example, discussion versus written update).", source, output)
    findings.extend(reviewUnsupportedClaims([fact.description for fact in sourceFacts if fact.origin!='unknown'],improvedDraft))
    for fact in sourceFacts:
        if fact.origin!='unknown':
            findings.extend(reviewContextualStatus(fact.description,improvedDraft))
            findings.extend(reviewContextualConditions(fact.description,improvedDraft))
            for item in reviewContextualCommitments(fact.description,improvedDraft):
                if not any(old.category=='unsupportedCommitment' and old.sourceEvidence==item.sourceEvidence and old.generatedText==item.generatedText for old in findings):findings.append(item)
    return findings
