"""Material ambiguity checks and revision-bound clarification integrity.

Exact source evidence is not inferred sender intent. Legacy IDs intentionally
require reanalysis after this binding change.
"""
import json
import re
from hashlib import sha256
from .emailSchemas import AmbiguityQuestion, Clarification, AudienceContext
from .textPassages import splitPassagesWithOffsets
from .numericalTiming import recognizeNumericalTiming,zonePattern


eodPattern=re.compile(r"\b(?:by|before)\s+(?:EOD|end of (?:the )?day)\b",re.I)
circlePattern=re.compile(r"\b(?:need to|please|let['’]s|(?:we|you) (?:should|will|must)|can (?:you|we)|could (?:you|we))\s+circle back\b",re.I)
decisionObjective=re.compile(r"\brequest (?:a )?decision\b",re.I)
decisionPattern=re.compile(r"(?:^|[.!?;:]\s*|\b(?:please|could you|can you|would you|will you)\s+)(?:decide|approve|choose|select|authorize)\s+([^.!?;\n]+)|\blet (?:me|us) know\s+((?:whether|which)\s+[^.!?;\n]+)|\b(?:need|request|ask for)\s+your\s+(?:decision|approval)\s+((?:on|about|whether|between)\s+[^.!?;\n]+)",re.I)


def deadlineDefinition(passage,end):
    """Only a directly attached definition resolves this EOD occurrence."""
    tail=passage[end:]
    definition=re.match(r"\s*\(([^)]*)\)",tail)
    if definition is None:definition=re.match(r"\s*(?:means|is|=|:)\s*([^;!?]+)",tail,re.I)
    if definition is None:return set()
    body=definition.group(1).strip()
    if re.search(r"\b(?:meeting|call|appointment|review|delivery)\b",body,re.I):return set()
    markers=recognizeNumericalTiming(body);known=set()
    if any(item.valueType=='clock' for item in markers):known.add('time')
    if any(item.valueType=='date' and not item.ambiguous for item in markers):known.add('date')
    if re.search(rf"\b{zonePattern}\b",body,re.I):known.add('time zone')
    return known


def findAmbiguities(originalDraft: str, audience: AudienceContext | None = None) -> list[AmbiguityQuestion]:
    questions=[]
    objective=audience.communicationObjectives.strip() if audience else ''
    # Only this existing audience field changes questions; cosmetic fields and
    # incoming context must not become sender-confirmed answer authority.
    objectiveKey=objective if decisionObjective.search(objective) else ''
    revision=sha256(originalDraft.encode('utf-8')).hexdigest()
    hasActionQuestion=False
    def add(category,question,passage,start,end,occurrenceStart,occurrenceEnd,kind):
        binding={'version':'clarificationV2','revision':revision,'objective':objectiveKey,'category':category,'passageStart':start,'passageEnd':end,'occurrenceStart':occurrenceStart,'occurrenceEnd':occurrenceEnd,'kind':kind}
        ambiguityId='ambiguity'+sha256(json.dumps(binding,sort_keys=True,separators=(',',':')).encode('utf-8')).hexdigest()[:32]
        if not any(item.ambiguityId==ambiguityId for item in questions):questions.append(AmbiguityQuestion(ambiguityId=ambiguityId,category=category,sourcePassage=passage,question=question))
    for span in splitPassagesWithOffsets(originalDraft):
        passage=span.passageText
        def local(category,question,match,kind):
            add(category,question,passage,span.startOffset,span.endOffset,span.startOffset+match.start(),span.startOffset+match.end(),kind)
        for match in circlePattern.finditer(passage):
            hasActionQuestion=True
            question=('Does ‘circle back’ mean a discussion, a written update, or a request for a decision? State the intended action and any decision needed.' if objectiveKey else 'Does ‘circle back’ mean a discussion, a written update, or another action? State the intended action.')
            local('requestedAction',question,match,'circleBack')
        for match in eodPattern.finditer(passage):
            known=deadlineDefinition(passage,match.end());missing=[item for item in ['date','time','time zone'] if item not in known]
            if missing:
                details=', '.join(missing[:-1])+' and '+missing[-1] if len(missing)>1 else missing[0]
                local('deadline',f'What {details} defines this end-of-day deadline?',match,'eod')
        for match in re.finditer(r"\b(?:proceed|go ahead)\s+(?:if|unless)\s+(?:we hear|you hear|there are|anyone)\b",passage,re.I):
            # Preserve explicit conditional capability. The conservative legacy
            # firm-execution check asks neutrally, never demands approval.
            if re.search(r"\b(?:can|could|may)\s*$",passage[:match.start()],re.I):continue
            local('approval','Can you proceed if no objections are received, or is explicit approval required?',match,'proceedCondition')
    if objectiveKey:
        concrete=False;unclear=[]
        for match in decisionPattern.finditer(originalDraft):
            target=next((group.strip() for group in match.groups() if group),'')
            if re.match(r"^(?:(?:on|about)\s+)?(?:it|this|that|something|anything)\s*[,;.!?]?$",target,re.I):unclear.append(match)
            else:concrete=True
        if not concrete and not hasActionQuestion:
            question='Which item or proposal are you asking the reader to decide on?' if unclear else 'What decision are you asking the recipients to make?'
            add('requestedAction',question,originalDraft,0,len(originalDraft),unclear[0].start() if unclear else 0,unclear[0].end() if unclear else len(originalDraft),'decisionObjective')
    return questions


def unresolvedQuestions(originalDraft: str, clarifications: list[Clarification], audience: AudienceContext | None = None) -> list[AmbiguityQuestion]:
    questions=findAmbiguities(originalDraft,audience);byId={question.ambiguityId:question for question in questions}
    for answer in clarifications:
        question=byId.get(answer.ambiguityId)
        if question is None or question.sourcePassage!=answer.sourcePassage:raise ValueError('A clarification no longer matches this source. Analyze the current draft again.')
    if len({answer.ambiguityId for answer in clarifications})!=len(clarifications):raise ValueError('Provide one answer per clarification question.')
    answered={answer.ambiguityId for answer in clarifications}
    return [question for question in questions if question.ambiguityId not in answered]
