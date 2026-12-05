"""Bounded contextual evidence and abstaining matches; never semantic proof."""
from dataclasses import dataclass, field
import re
from .textPassages import splitPassagesWithOffsets
from .sourceInformation import clauseBoundary
from .numericalTiming import recognizeNumericalTiming,subjectTokens,smallNumbers,tensNumbers


contextStop=set('the a an i we you he she they it please hi hello dear thanks thank best regards subject re is are was were be been being has have had will shall can could may might must not no never now still remains remain estimated estimate approximate approximately preliminary final finalized pending confirmed unconfirmed approved proposed proposed tentative resolved unresolved fixed corrected completed finished ready expected anticipated definite booked included to of for in on at by with and or but before after if unless needed requested wanted would like want needed afterward'.split())
contextStop.update({'approve','confirm','resolve','complete','book'})
contextStop.update({'excellent','outstanding','impressive','wonderful','great','attached','attachment','attachments','included','inclusion'})
nameStop=contextStop|set('Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March April May June July August September October November December Equipment Send Review Confirm Discuss Provide Share We I You The Please PM AM UTC GMT'.lower().split())
nameStop.update({'first','second','third','fourth','fifth','sixth','seventh','eighth','ninth','tenth'})
nameStop.update(smallNumbers);nameStop.update(tensNumbers)
nameStop.update({'both','excellent','great','wonderful','outstanding','impressive','if','once','after'})
wordAliases={'sent':'send','sending':'send','sharing':'share','shared':'share','provided':'provide','providing':'provide','reviewed':'review','reviewing':'review','booking':'book','booked':'book','approved':'approve','approval':'approve','confirmed':'confirm','confirmation':'confirm','costs':'cost','finished':'complete','completed':'complete','completion':'complete','planned':'plan','planning':'plan','arrangements':'arrangement'}


def explicitEntities(text):
    names=set()
    for match in re.finditer(r'\b[A-Z][A-Za-z]*(?:\s+[A-Z][A-Za-z]*)*\b',text):
        words=[word.lower() for word in match.group().split() if word.lower() not in nameStop]
        if words:names.add(' '.join(words))
    # Existing short decision labels must remain distinct, including A/B.
    names.update(match.group().lower() for match in re.finditer(r'\b(?:venue|option|site)\s+[A-Za-z0-9]+\b',text,re.I))
    return names


def contextualTokens(text):
    clean=text
    for item in reversed(recognizeNumericalTiming(text)):
        clean=clean[:item.startOffset]+' '+clean[item.endOffset:]
    clean=re.sub(r'^\s*(?:if|unless|provided that)\b[^,]*,',' ',clean,flags=re.I)
    clean=re.split(r'\b(?:if|unless|provided that|subject to)\b',clean,flags=re.I)[0]
    clean=re.sub(r'\b\w+\b',lambda match:wordAliases.get(match.group().lower(),match.group().lower()),clean)
    # Reuse numerical noun normalization, but not its value comparisons.
    tokens={wordAliases.get(word,word) for word in subjectTokens(clean) if word not in contextStop and not word.isdigit()}
    tokens.update(re.findall(r'\b(?:send|share|provide|review|bring|discuss|validate)\b',clean))
    subject=re.match(r'^\s*(?:the\s+)?([a-z][a-z -]{0,100}?)\s+(?:is|are|was|were|remains?|has|have)\b',text,re.I)
    if subject:
        tokens.update(wordAliases.get(word,word) for word in re.findall(r'[a-z]+',subject.group(1).lower()) if word not in contextStop)
    if re.search(r'\b(?:provide|share|send)\s+(?:an?\s+)?update\b|\bfollow\s+up\b',text,re.I):tokens.add('followup')
    if re.search(r'\bapproval\b',text,re.I):tokens.add('approval')
    return tokens


def objectAnchors(text):
    anchors=set()
    for match in re.finditer(r'(?=\b(?:the|an?|our|your)\s+([a-z]+(?:\s+[a-z]+){0,2}))',text,re.I):
        for word in match.group(1).lower().split():
            if word in {'is','are','was','were','will','can','could','and','or','if','after','before','of','for','to'}:break
            if word not in contextStop and word not in {'new','updated','revised'}:anchors.add(word.rstrip('s'))
    return anchors


def contextualMatch(source,candidates):
    """Return a unique supported candidate index; ties/conflicts abstain."""
    if not source.strip():return None
    exact=[i for i,text in enumerate(candidates) if text==source]
    if len(exact)==1:return exact[0]
    if len(exact)>1:return None  # No invented occurrence correspondence.
    entities=explicitEntities(source);tokens=contextualTokens(source)
    ranked=[]
    for index,candidate in enumerate(candidates):
        otherEntities=explicitEntities(candidate)
        if entities and otherEntities and not entities & otherEntities:continue
        other=contextualTokens(candidate);overlap=tokens & other
        if not overlap:continue
        aObjects=objectAnchors(source);bObjects=objectAnchors(candidate)
        if aObjects and bObjects and not aObjects & bObjects:continue
        namedWords=set(' '.join(entities|otherEntities).split())
        if entities and otherEntities and tokens-namedWords and other-namedWords and not (tokens-namedWords)&(other-namedWords):continue
        entityAgreement=len(entities & otherEntities)
        ranked.append(((entityAgreement,len(overlap)),index))
    if not ranked:return None
    ranked.sort(reverse=True)
    if len(ranked)>1 and ranked[0][0]==ranked[1][0]:
        tied=[index for score,index in ranked if score==ranked[0][0]]
        containing=[index for index in tied if all(candidates[other] in candidates[index] for other in tied)]
        if len(containing)==1:return containing[0]  # Explicit contiguous status header.
        return None
    score,index=ranked[0]
    # Only a uniquely ranked, conflict-free candidate survives. Short status
    # and passive statements may have one stable object; this is not certainty.
    if score[0] or score[1]>=1:return index
    return None


@dataclass(frozen=True)
class ContextEvidence:
    text: str
    startOffset: int | None
    endOffset: int | None
    passage: str
    passageStart: int | None
    passageEnd: int | None
    entities: tuple[str,...] | None = None
    document: str = field(default='',repr=False,compare=False)


def contextualClauses(text):
    records=[];parentEntities=set();previousEnd=0;previousText=''
    for span in splitPassagesWithOffsets(text):
        gap=text[previousEnd:span.startOffset]
        # Inherit only within an explicitly named block, never across a blank
        # paragraph or a new bullet. A new explicit subject replaces the scope.
        if re.search(r'\n[ \t]*\n',gap) or re.match(r'\s*[-*•]\s+',span.passageText):parentEntities=set();previousText=''
        boundaries=list(clauseBoundary.finditer(span.passageText))
        # An explicit new named subject after and is a separate association.
        boundaries+=list(re.finditer(r'\s+and\s+(?=[A-Z][A-Za-z]*(?:\s+[A-Z][A-Za-z]*)*\s+[a-z])',span.passageText))
        boundaries=sorted({(match.start(),match.end()):match for match in boundaries}.values(),key=lambda match:match.start())
        starts=[0]+[match.end() for match in boundaries];ends=[match.start() for match in boundaries]+[len(span.passageText)]
        for begin,end in zip(starts,ends):
            raw=span.passageText[begin:end];clause=raw.strip()
            if clause:
                start=span.startOffset+begin+len(raw)-len(raw.lstrip())
                names=explicitEntities(clause)
                for marker in recognizeNumericalTiming(clause):names-=explicitEntities(marker.excerpt)
                names-={'these','those','this','that'}
                # A capitalized continuation noun already used in the parent
                # is not a new named supplier (e.g. Implementation/Training).
                continuation=bool(parentEntities) and names and all(re.search(r'\b'+re.escape(name)+r'\b',previousText) for name in names)
                if continuation or (len(parentEntities)==1 and names and names<={'implementation','delivery','training','cost','price','setup','support'}):names=set()
                if not names and re.match(r'^(?:I|We|You|They|He|She|It)\b',clause):parentEntities=set()
                if names:parentEntities=names
                entities=names or parentEntities
                records.append(ContextEvidence(clause,start,start+len(clause),span.passageText,span.startOffset,span.endOffset,tuple(sorted(entities)),text))
                previousText+=' '+clause
        if re.match(r'^(?:Hi|Hello|Dear|Thanks|Regards)\b',span.passageText,re.I):parentEntities=set();previousText=''
        previousEnd=span.endOffset
    return records


def evidenceEntities(evidence):
    return set(evidence.entities) if evidence.entities is not None else explicitEntities(evidence.text)


def evidenceForSpan(records,start,end):
    return next((item for item in records if item.startOffset is not None and item.startOffset<=start and end<=item.endOffset),None)


def associationTokens(text):
    # Marker TYPES help associate a cost or duration even when its value changed.
    # Values never contribute to matching rank; swaps must remain detectable.
    tokens=contextualTokens(text)
    for item in recognizeNumericalTiming(text):
        if item.valueType=='amount':tokens.add('marker:amount')
        elif item.valueType=='measurement':tokens.add('marker:'+item.unit)
    return tokens


def matchContextEvidences(source,candidates):
    """Return nonconflicting, span-backed counterparts, including split passages.

    Explicit entity bindings are shared with numerical matching. This associates
    evidence only; it never certifies semantic equivalence or qualifications.
    """
    names=evidenceEntities(source)
    if len(names)!=1:return []
    sourceTokens=associationTokens(source.text)-set(' '.join(names).split())
    ranked=[]
    for item in candidates:
        other=evidenceEntities(item)
        if other!=names:continue
        tokens=associationTokens(item.text)-set(' '.join(other).split())
        overlap=sourceTokens & tokens
        if not overlap:continue
        aObjects=objectAnchors(source.text);bObjects=objectAnchors(item.text)
        if aObjects and bObjects and not aObjects & bObjects:continue
        ranked.append((item,overlap,len(tokens-sourceTokens)))
    if not ranked:return []
    # Prefer the fullest topic coverage, then exclude evidence wholly covered
    # by a narrower counterpart. Distinct tied occurrences remain uncertain.
    selected=[];covered=set()
    for item,overlap,extra in sorted(ranked,key=lambda entry:(-len(entry[1]),entry[2],len(entry[0].text))):
        if overlap<=covered:continue
        tied=[other for other,shared,unused in ranked if shared==overlap]
        if len(tied)>1 and not all(other.text in item.text for other in tied):return []
        if sum(other.text==item.text for other in tied)>1:return []
        selected.append(item);covered|=overlap
    return selected


def scopedBulletEvidence(text):
    """Keep a heading and its complete bullet run as one exact source span.

    A heading qualifies all following bullets, not merely the first one. Stop
    at a non-bullet line or paragraph boundary; never invent stitched quotes.
    """
    pattern=r'(?m)^[^\n]{1,160}:\r?\n[ \t]*(?:[-*•]\s+|\d+[.)]\s+)[^\n]+(?:\r?\n[ \t]*(?:[-*•]\s+|\d+[.)]\s+)[^\n]+)*'
    return [ContextEvidence(m.group(),m.start(),m.end(),m.group(),m.start(),m.end(),None,text) for m in re.finditer(pattern,text)]


def matchContextEvidence(source,candidates):
    exact=[item for item in candidates if item.text==source.text and (not evidenceEntities(source) or not evidenceEntities(item) or evidenceEntities(source)==evidenceEntities(item))]
    if len(exact)==1:return exact[0]
    if len(exact)>1:return None
    scoped=[item for item in candidates if re.match(r'^[^\n]{1,160}:\r?\n[ \t]*(?:[-*•]|\d+[.)])',item.text)]
    index=contextualMatch(source.text,[item.text for item in scoped])
    if index is not None:return scoped[index]
    selected=matchContextEvidences(source,candidates)
    if selected:
        if len(selected)==1:return selected[0]
        documents={item.document for item in selected}
        if len(documents)==1 and '' not in documents and all(item.startOffset is not None for item in selected):
            start=min(item.startOffset for item in selected);end=max(item.endOffset for item in selected)
            names=evidenceEntities(source)
            between=[item for item in candidates if item.startOffset is not None and start<=item.startOffset<end]
            # Never stitch noncontiguous quotations or include another subject.
            if all(evidenceEntities(item)==names for item in between):
                text=selected[0].document[start:end]
                return ContextEvidence(text,start,end,text,start,end,tuple(sorted(names)),selected[0].document)
        return None
    # Keep the established abstaining lexical matcher for evidence without an
    # explicit shared subject; never let it bypass conflicting inherited names.
    names=evidenceEntities(source)
    eligible=[item for item in candidates if not names or not evidenceEntities(item) or names & evidenceEntities(item)]
    index=contextualMatch(source.text,[item.text for item in eligible])
    return eligible[index] if index is not None else None
