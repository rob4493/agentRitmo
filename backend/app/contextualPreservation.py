"""Localized, bounded preservation concerns; human review remains mandatory."""
import re
from .emailSchemas import Finding
from .contextualEvidence import ContextEvidence,contextualClauses,matchContextEvidence,contextualMatch,explicitEntities,contextualTokens,evidenceEntities
from .sourceInformation import recognizeSourceInformation
from .numericalTiming import recognizeNumericalTiming


def reviewMatch(source,outputs):
    matched=matchContextEvidence(source,outputs)
    if matched is not None:return matched
    # A non-authoritative warning may quote identical candidate wording while
    # explicitly leaving its occurrence unknown. Never choose between distinct
    # plausible passages, and never manufacture ordinal correspondences.
    names=evidenceEntities(source)
    outputs=[item for item in outputs if not names or not evidenceEntities(item) or names & evidenceEntities(item)]
    texts=list(dict.fromkeys(item.text for item in outputs))
    index=contextualMatch(source.text,texts)
    if index is not None:
        candidates=[item for item in outputs if item.text==texts[index]]
        if len(candidates)>1 and len({item.passage for item in candidates})==1:
            return ContextEvidence(texts[index],None,None,candidates[0].passage,None,None)
    return None


def statusCues(text):
    cues=set()
    for item in recognizeSourceInformation(text):
        if item.kind=='action' and item.value=='completedAction':cues.add(('completion',item.polarity))
        elif item.kind=='status' and item.value not in {'improved','delivered','achieved'}:
            if item.value=='unresolved':cues.add(('resolution','unresolved' if item.polarity!='negative' else 'notUnresolved'))
            elif item.value=='resolved':cues.add(('resolution','resolved' if item.polarity=='positive' else 'unresolved' if item.polarity=='negative' else 'uncertainResolution'))
            elif item.value=='completed':cues.add(('completion',item.polarity))
            else:cues.add((item.value,item.polarity))
        elif item.kind=='qualification' and item.value in {'estimated','approximate','preliminary','proposed','tentative','unconfirmed','pending','unknown'}:
            cues.add(({'approximate':'estimated'}.get(item.value,item.value),item.polarity))
    # Narrow lexical equivalents absent from the legacy extractor do not change
    # its public categories or existing fixture IDs.
    if re.search(r'\b(?:anticipated|approximate|expected)\b',text,re.I):cues.add(('estimated','positive'))
    if re.search(r'\b(?:finished|finalized|finalised)\b',text,re.I):
        cues.add(('completion','negative' if re.search(r"\b(?:not|never)\s+(?:yet\s+)?(?:finished|finalized|finalised)",text,re.I) else 'positive'))
    return cues


def negativeAction(text):
    return bool(re.search(r"\b(?:do not|does not|did not|will not|must not|cannot|never)\b|\b(?:don|doesn|didn|won|can)['’]t\b",text,re.I))


def reviewContextualStatus(original,adapted):
    findings=[];outputs=contextualClauses(adapted)
    for match in re.finditer(r'(?m)^[^\n]{1,160}:\n[ \t]*[-*][^\n]+',adapted):
        outputs.append(ContextEvidence(match.group(),match.start(),match.end(),match.group(),match.start(),match.end()))
    for source in contextualClauses(original):
        output=reviewMatch(source,outputs)
        if output is None or source.text==output.text:continue
        a=statusCues(source.text);b=statusCues(output.text)
        if a!=b and (a or b):
            category='statusChanged' if any(key=='resolution' for key,value in a|b) else 'decisionStatusChanged'
            findings.append(Finding(category=category,severity='warning',explanation='A localized status or qualification changed or is no longer explicit. Check the status and its scope; unspecified information is not confirmed.',sourceEvidence=source.passage,generatedText=output.passage))
        if negativeAction(source.text)!=negativeAction(output.text):
            findings.append(Finding(category='changedAction',severity='warning',explanation='A related action may have changed polarity. Verify which action is prohibited, negated or intended.',sourceEvidence=source.passage,generatedText=output.passage))
    return findings


def commitmentKind(text):
    cues={item.value for item in recognizeSourceInformation(text) if item.kind=='action'}
    normalized={'conditionalOffer':'capability','intention':'plan','plannedAction':'plan','firmCommitment':'firm','obligation':'obligation','requestedAction':'request','completedAction':'completed','capability':'capability','prohibitedAction':'prohibited'}
    kinds={normalized[value] for value in cues if value in normalized}
    if re.search(r'\b(?:recommend|recommendation|suggest)\b',text,re.I):kinds.add('recommendation')
    if not kinds:
        if re.search(r'\b(?:will|shall)\b|\b(?:is|are|has been|have been)\s+(?:now\s+)?(?:scheduled|arranged)\b',text,re.I):kinds.add('firm')
        elif re.search(r'\b(?:must|need to|required to)\b',text,re.I):kinds.add('obligation')
        elif re.search(r'\b(?:can|could|able to)\s+\w+',text,re.I):kinds.add('capability')
        elif re.search(r'\b(?:is|are)\s+(?:now\s+)?included\b',text,re.I):kinds.add('included')
    return next(iter(kinds)) if len(kinds)==1 else None


def reviewContextualCommitments(original,adapted):
    findings=[];outputs=contextualClauses(adapted)
    for source in contextualClauses(original):
        output=reviewMatch(source,outputs)
        if output is None or source.text==output.text:continue
        a=commitmentKind(source.text);b=commitmentKind(output.text)
        if a and b and a!=b and a!='prohibited' and b!='prohibited':
            category='offerChangedToRequirement' if a=='capability' and b in {'request','obligation'} else 'commitmentStrengthChanged'
            findings.append(Finding(category=category,severity='warning',explanation=f'A localized action changed from {a} wording to {b} wording. Compare the action, obligation and commitment strength; review the source meaning.',sourceEvidence=source.passage,generatedText=output.passage))
    return findings


def conditionCues(text):
    cues=[]
    pattern=r'\b(?:only if|if|unless|provided that|subject to)\b|\b(?:after|once|when)\s+(?=(?:(?:you|we)\s+)?(?:approval|approve|approved)\b)'
    for match in re.finditer(pattern,text,re.I):
        tail=text[match.end():]
        # Fronted conditions end at a comma; trailing conditions retain their
        # exact trigger wording. Reworded triggers are reviewable, not equated.
        tail=re.split(r'[,;.!?]',tail,maxsplit=1)[0].strip().lower()
        tail=tail.replace("you'd",'you would').replace('you’d','you would')
        cues.append((match.group().strip().lower(),re.sub(r'\s+',' ',tail)))
    return tuple(cues)


def reviewContextualConditions(original,adapted):
    findings=[];outputs=contextualClauses(adapted)
    for source in contextualClauses(original):
        output=reviewMatch(source,outputs)
        if output is None or source.text==output.text:continue
        a=conditionCues(source.text);b=conditionCues(output.text)
        if a!=b and (a or b):
            findings.append(Finding(category='conditionChanged',severity='warning',explanation='A related action has a removed, added or reworded trigger or dependency. Review its condition, polarity, scope and intended recipient; this is not proof of contradiction.',sourceEvidence=source.passage,generatedText=output.passage))
    return findings


def emailIdentities(text):
    lines=[match for match in re.finditer(r'(?m)^\s*[^\r\n]+',text) if match.group().strip()]
    greeting=None;signature=None
    if lines:
        first=lines[0].group().strip()
        match=re.fullmatch(r'(?:Hi|Hello|Dear)\s+([^,!]+)[,!]?',first,re.I)
        if match:greeting=(match.group(1).strip(),first)
    if len(lines)>=2 and re.fullmatch(r'(?:best(?: regards)?|kind regards|regards|thanks(?: again)?|thank you|sincerely)[,!]?',lines[-2].group().strip(),re.I):
        last=lines[-1].group().strip()
        if len(last)<=80 and re.fullmatch(r"[^\W\d_][\w .,'’\-]*",last):signature=last
    return greeting,signature


def reviewIdentity(original,adapted):
    findings=[];(aGreeting,aSignature)=emailIdentities(original);(bGreeting,bSignature)=emailIdentities(adapted)
    if aSignature!=bSignature and (aSignature or bSignature):
        findings.append(Finding(category='senderIdentityChanged',severity='warning',explanation='The sender sign-off name is missing, introduced or changed. Body mentions do not establish signature identity.',sourceEvidence=aSignature or '',generatedText=bSignature or ''))
    if aGreeting and (not bGreeting or aGreeting[0].casefold()!=bGreeting[0].casefold()):
        # The recipient-specific category/evidence taxonomy remains adjudication
        # dependent. Use an existing passage-review category, not a new contract.
        findings.append(Finding(category='sourcePassageChanged',severity='warning',explanation='The explicitly supplied greeting recipient is missing or changed. Verify the intended recipient; no identity was inferred.',sourceEvidence=aGreeting[1],generatedText=bGreeting[1] if bGreeting else ''))
    sources=contextualClauses(original);outputs=contextualClauses(adapted)
    for source in sources:
        names=explicitEntities(source.text)
        if not names or source.text in adapted or re.match(r'\s*(?:Hi|Hello|Dear|Thanks|Regards)\b',source.text,re.I):continue
        # Reorganization is not identity replacement. Search all candidates for
        # the original explicit entity before considering a different entity.
        if any(names & explicitEntities(item.text) for item in outputs):continue
        topics=contextualTokens(source.text)-set(' '.join(names).split())
        candidates=[item for item in outputs if explicitEntities(item.text) and not names & explicitEntities(item.text) and topics & (contextualTokens(item.text)-set(' '.join(explicitEntities(item.text)).split()))]
        if len(candidates)==1:
            findings.append(Finding(category='sourcePassageChanged',severity='warning',explanation='An explicitly named subject differs in a possible corresponding passage. Verify identity and association; the match is tentative.',sourceEvidence=source.passage,generatedText=candidates[0].passage))
    return findings


def positiveAccomplishment(text):
    if re.search(r'\b(?:will|shall|plan|planning|intend|may|might|if|unless)\b',text,re.I) or text.rstrip().endswith('?'):return False
    if re.search(r"\b(?:not|never|no)\b|n['’]t",text,re.I):return False
    return bool(re.search(r'\b(?:achieved|completed|finished|delivered|doubled|exceeded|launched)\b',text,re.I))


def claimKinds(text):
    kinds=set()
    negative=bool(re.search(r"\b(?:not|never|no)\b|n['’]t",text,re.I))
    if re.search(r'\b(?:excellent|outstanding|impressive|wonderful)\b|\bgreat (?:work|job)\b|\blove (?:the|your)\b',text,re.I) and not negative:kinds.add('praise')
    if positiveAccomplishment(text):kinds.add('accomplishment')
    if re.search(r'\b(?:therefore|as a result|because|means|which will|will ensure|will eliminate|will prevent|results in)\b',text,re.I):kinds.add('explanation')
    if re.search(r'\battach(?:ed|ments?)\b|\b(?:copy|data|report|quote|equipment|setup) (?:is |are )?included\b',text,re.I) and not negative and not re.search(r'\b(?:can|could|may|might|will|if)\b',text,re.I):kinds.add('attachment')
    if re.search(r'\b(?:solution|solve|fix by|resolve by)\b',text,re.I):kinds.add('solution')
    if re.search(r'\b(?:guaranteed|definitely|certainly|no risk|always succeeds)\b',text,re.I):kinds.add('assurance')
    if re.search(r'\b(?:is|are|has been|have been)\s+(?:now\s+)?(?:approved|confirmed|booked)\b',text,re.I) and not negative:kinds.add('approval')
    return kinds


def reviewUnsupportedClaims(sourceTexts,adapted):
    findings=[];sources=[item for text in sourceTexts for item in contextualClauses(text)]
    categories={'praise':'inventedPraise','accomplishment':'unsupportedAccomplishment','explanation':'unsupportedExplanation','attachment':'unsupportedAddition','solution':'unsupportedAddition','assurance':'unsupportedAddition','approval':'unsupportedAddition'}
    for output in contextualClauses(adapted):
        source=reviewMatch(output,sources)
        def actionGroup(text):
            patterns={'writing':r'\b(?:send|sent|share|provide|submit|write)\b','review':r'\b(?:review|inspect|check|verify|validate|assess)\b','approval':r'\b(?:approve|authorize)\b','discussion':r'\b(?:discuss|talk)\b','delivery':r'\b(?:bring|deliver)\b'}
            groups={key for key,pattern in patterns.items() if re.search(pattern,text,re.I)}
            return next(iter(groups)) if len(groups)==1 else None
        a=commitmentKind(source.text) if source else None;b=commitmentKind(output.text)
        differentAction=source and actionGroup(source.text) and actionGroup(output.text) and actionGroup(source.text)!=actionGroup(output.text)
        if b=='firm' and not negativeAction(output.text) and (a not in {'firm','obligation'} or differentAction):
            parent=source or reviewMatch(ContextEvidence(output.passage,output.passageStart,output.passageEnd,output.passage,output.passageStart,output.passageEnd),sources)
            findings.append(Finding(category='unsupportedCommitment',severity='warning',explanation='A localized firm commitment or arrangement lacks the same supported action and strength. Verify sender intent and authority.',sourceEvidence=parent.passage if parent else '',generatedText=output.passage))
        supported=claimKinds(source.text) if source else set()
        for kind in sorted(claimKinds(output.text)-supported):
            # New categorical approval is already a status concern when a
            # related explicit pending/negative approval status exists.
            if kind=='approval' and source and statusCues(source.text):continue
            findings.append(Finding(category=categories[kind],severity='warning',explanation=f'A localized {kind} claim may be new or unsupported for this subject. Check its source support; this is a bounded review concern.',sourceEvidence=source.passage if source else '',generatedText=output.passage))
    return findings


def assertionCues(text):
    cues={('status',key,value) for key,value in statusCues(text)}
    cues.update(('marker',str(item.key())) for item in recognizeNumericalTiming(text))
    kind=commitmentKind(text)
    if kind:cues.add(('commitment',kind))
    if re.search(r'\b(?:confirmed|definite|booked|scheduled|arranged)\b',text,re.I):cues.add(('arrangement','negative' if negativeAction(text) or re.search(r'\bnot\b',text,re.I) else 'positive'))
    if re.search(r'\b(?:expected|expect|expects)\b',text,re.I):cues.add(('expectation','uncertain'))
    if re.search(r'\b(?:solution|solve|fix by|resolve by)\b',text,re.I):cues.add(('solution','proposed'))
    return cues


def reviewIncomingAuthority(original,adapted,incoming,confirmedTexts=(),confirmedBindings=()):
    if not incoming.strip():return []
    findings=[];context=contextualClauses(incoming)
    authority=contextualClauses(original)+[item for text in confirmedTexts for item in contextualClauses(text)]
    for output in contextualClauses(adapted):
        if output.text in original:continue
        incomingMatch=reviewMatch(output,context)
        if incomingMatch is None:continue
        outputCues=assertionCues(output.text)
        supported=reviewMatch(output,authority)
        if supported:
            authorized=assertionCues(supported.text)
            for passage,answer in confirmedBindings:
                if passage in supported.passage:authorized|=assertionCues(answer)
            if output.text==supported.text or outputCues and outputCues<=authorized:continue
        literal=output.text==incomingMatch.text
        if literal or outputCues & assertionCues(incomingMatch.text):
            findings.append(Finding(category='incomingContextAddition',severity='warning',explanation='This passage may import incoming-email information without independent sender-source support. Verify facts, uncertainty, speaker and authority; a bounded paraphrase match is not proof of origin.',sourceEvidence=incomingMatch.passage,generatedText=output.passage))
    return findings
