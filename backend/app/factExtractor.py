import re
from hashlib import sha256
from .ambiguityChecker import findAmbiguities, unresolvedQuestions
from .emailSchemas import AnalysisResult, SourceFact, AudienceContext, Clarification
from .textPassages import splitPassagesWithOffsets
from .sourceInformation import recognizeSourceInformation

categoryPatterns = [
    ("accessibility", r"step[- ]free|wheelchair|accessib|stairs|ramp|screen reader|captions"),
    ("unresolvedIssue", r"unresolved|not (?:yet )?(?:resolved|fixed)|outstanding issue|still .*timeouts?"),
    ("uncertainty", r"\bmay\b|\bmight\b|uncertain|unconfirmed|no confirmed|not confirmed|no .*date"),
    ("risk", r"\brisk\b|\bfail|\bmiss(?:ed)?\b|shortfall|fell short"),
    ("importantLimitation", r"\bnot\b|\bno\b|\blacks?\b|\bwithout\b|limitation|\bexceed|\bmissed\b|shortfall"),
    ("requestedAction", r"\bplease\b|\basked\b|\bneed to\b|\bmust\b|\brequired\b|feedback|action required"),
    ("commitment", r"\b(?:i|we) (?:will|commit|guarantee)\b|\b(?:i|we)['’]ll\b"),
    ("deadline", r"\b(?:by|before|deadline|due)\b"),
    ("date", r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\b|\b\d{4}-\d{2}-\d{2}\b"),
    ("accomplishment", r"\bimproved\b|\bcompleted\b|\bdeployed\b|\bdelivered\b|\bachieved\b"),
    ("technicalFact", r"\bversion\b|authentication|notifications|CSV|dataset|\bsoftware\b"),
]

def passageCategories(passage: str) -> list[str]:
    categories = [category for category, pattern in categoryPatterns if re.search(pattern, passage, re.I)]
    states=[item for item in recognizeSourceInformation(passage) if item.kind=='status']
    unresolvedCues=[item for item in states if item.value=='unresolved']
    if 'unresolvedIssue' in categories and unresolvedCues and not any(item.polarity=='positive' for item in unresolvedCues) and not re.search(r'outstanding issue|still .*timeouts?|not (?:yet )?(?:resolved|fixed)',passage,re.I):
        categories.remove('unresolvedIssue')
    achievements=[item for item in states if item.value in {'improved','completed'}]
    if 'accomplishment' in categories and achievements and all(item.polarity=='negative' for item in achievements):
        categories.remove('accomplishment')
    positiveResolution=any(item.value=='resolved' and item.polarity=='positive' for item in states)
    conflictingResolution=any((item.value=='resolved' and item.polarity!='positive') or item.value=='unresolved' for item in states)
    # A broad category cannot carry multiple action/entity states safely. Keep
    # mixed resolution cues internal instead of claiming the whole passage resolved.
    if positiveResolution and not conflictingResolution:categories.append('resolvedIssue')
    return categories or ["technicalFact"]

def extractFacts(originalDraft: str, audience: AudienceContext | None = None, clarifications: list[Clarification] | None = None) -> AnalysisResult:
    answers = clarifications or []
    unresolvedQuestions(originalDraft, answers, audience)
    questions = findAmbiguities(originalDraft, audience)
    passages = splitPassagesWithOffsets(originalDraft)
    facts = []
    for index, evidence in enumerate(passages):
        passage=evidence.passageText
        assert originalDraft[evidence.startOffset:evidence.endOffset]==passage
        categories = passageCategories(passage)
        factId = "fact" + sha256(f"{index}:{passage}".encode()).hexdigest()[:12]
        # Exact quotations establish what the sender wrote, not whether the claim is true.
        origin = "unknown" if any(question.sourcePassage in passage or passage in question.sourcePassage for question in questions) else "explicitSource"
        recognized=recognizeSourceInformation(passage,evidence.startOffset)
        assert all(originalDraft[item.startOffset:item.endOffset]==item.sourcePassage for item in recognized)
        cueLabels=list(dict.fromkeys(f'{item.kind} {item.value} ({item.polarity})' for item in recognized))
        caution=('Explicit source cues: '+', '.join(cueLabels)+'. Clause-local cues are not verified facts or complete action/condition relationships; human review required.' if cueLabels else 'Rule-based candidate; human verification required.')
        facts.append(SourceFact(extractionUncertainty=caution,factId=factId, category=categories[0], categories=categories, description=passage, sourcePassage=passage, origin=origin))
    context = []
    for answer in answers:
        question = next(item for item in questions if item.ambiguityId == answer.ambiguityId)
        context.append(SourceFact(factId=answer.ambiguityId, category=question.category, categories=[question.category], description=answer.answer, sourcePassage=answer.sourcePassage, origin="userConfirmedContext", evidenceSource="clarification", extractionUncertainty="Sender supplied this clarification; verify its accuracy."))
    if audience and audience.requiredDetails.strip():
        context.append(SourceFact(factId="contextRequiredDetails", category="technicalFact", categories=["technicalFact"], description=audience.requiredDetails, sourcePassage=audience.requiredDetails, origin="userConfirmedContext", evidenceSource="audienceContext", extractionUncertainty="Sender-specified preservation guidance, not an inferred source claim."))
    return AnalysisResult(facts=facts, confirmedContext=context, ambiguities=unresolvedQuestions(originalDraft, answers, audience), senderIntent=audience.communicationObjectives if audience else "Confirm the sender's goals before generation.", limitations=["Rule-based, overlapping categories are incomplete. Exact source evidence is verified; interpretations and factual truth are not. Clarifications are sender-provided context."])
