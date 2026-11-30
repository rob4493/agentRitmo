from .emailSchemas import Finding, ValidationResult, AudienceContext, Clarification
from .factExtractor import extractFacts
from .contentReview import reviewContent
from .changeExplainer import explainChanges
from .numericalTiming import reviewNumericalTiming
from .contextualPreservation import reviewIdentity

def validateMeaning(originalDraft: str, improvedDraft: str, audience: AudienceContext | None = None, clarifications: list[Clarification] | None = None) -> ValidationResult:
    findings = []
    def addFinding(category: str, explanation: str, evidence: str = "", output: str = ""):
        # Keep relevant evidence only; repeating a full 20,000-character draft per warning bloats responses.
        findings.append(Finding(category=category, severity="warning", explanation=explanation, sourceEvidence=evidence, generatedText=output))
    confirmedTexts=[answer.answer for answer in clarifications or []]+([audience.requiredDetails] if audience else [])
    findings.extend(reviewNumericalTiming(originalDraft,improvedDraft,confirmedTexts))
    findings.extend(reviewIdentity(originalDraft,improvedDraft))
    # Deliberately conservative: paraphrases also trigger review, avoiding false semantic guarantees.
    rawSourceFacts = extractFacts(originalDraft).facts
    for fact in rawSourceFacts:
        if fact.sourcePassage not in improvedDraft:
            addFinding("sourcePassageChanged", "An original passage is missing or reworded; verify all facts, uncertainty and actions.", fact.sourcePassage)
    sourcePassages = {fact.sourcePassage for fact in rawSourceFacts}
    for fact in extractFacts(improvedDraft).facts:
        if fact.sourcePassage not in sourcePassages:
            addFinding("unsupportedOrReworded", "New or rewritten passage needs source verification.", output=fact.sourcePassage)
    analysis = extractFacts(originalDraft, audience, clarifications)
    return ValidationResult(findings=reviewContent(analysis, improvedDraft) + findings, changeDetails=explainChanges(originalDraft, improvedDraft, analysis))
