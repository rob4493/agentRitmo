"""Bounded English numerical/timing evidence; matching is not semantic verification.

Offsets always address the input string. Currency symbols remain symbols, relative
dates are never resolved, and uncertain associations remain review findings.
"""
from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
import re
from .emailSchemas import Finding
from .textPassages import splitPassagesWithOffsets


smallNumbers=dict(zip('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(),range(20)))
tensNumbers=dict(zip('twenty thirty forty fifty sixty seventy eighty ninety'.split(),range(20,100,10)))
wordToken=r'(?:'+ '|'.join([*smallNumbers,*tensNumbers,'hundred','thousand','million'])+r')'
numberWords=rf'{wordToken}(?:(?:[ -]+(?:and[ -]+)?){wordToken})*'
numberToken=rf'(?:[+−-]?(?:\d{{1,3}}(?:,\d{{3}})+|\d+)(?:\.\d+)?|{numberWords})'
months='January February March April May June July August September October November December'.split()
monthPattern='(?:'+'|'.join(months)+')'
weekdayPattern=r'(?:(?:last|next|this)\s+)?(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)'
datePattern=rf'(?:{monthPattern}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?|\d{{1,2}}(?:st|nd|rd|th)?\s+{monthPattern}(?:\s+\d{{4}})?|\d{{4}}-\d{{2}}-\d{{2}}|\d{{1,2}}/\d{{1,2}}/\d{{2,4}})'
clockPattern=r'(?:\b(?:1[0-2]|0?[1-9])(?::[0-5]\d)?\s*[ap]\.?m\.?|\b(?:[01]?\d|2[0-3]):[0-5]\d)(?!\w)'
zonePattern=r'(?:UTC(?:[+-]\d{1,2}(?::\d{2})?)?|GMT(?:[+-]\d{1,2})?|EST|EDT|CST|CDT|MST|MDT|PST|PDT|CET|CEST|[A-Za-z_]+/[A-Za-z_]+)'
timingPattern=re.compile(rf'\b(?:(?:immediately|shortly|right)\s+)?(?:by|before|after|on|at|until|since)\s+(?:(?:the|a)\s+)?(?:meeting|review|approval|launch|deadline)\b|\b{datePattern}\b|\b{weekdayPattern}\b|{clockPattern}(?:\s+{zonePattern}\b)?',re.I)
units={'hours':'hour','hour':'hour','hrs':'hour','hr':'hour','minutes':'minute','minute':'minute','mins':'minute','min':'minute','seconds':'second','second':'second','secs':'second','sec':'second','days':'day','day':'day','weeks':'week','week':'week','months':'month','month':'month','years':'year','year':'year','kg':'kg','kilograms':'kg','kilogram':'kg','g':'g','grams':'g','gram':'g','km':'km','kilometers':'km','kilometer':'km','kilometres':'km','kilometre':'km','meters':'m','meter':'m','metres':'m','metre':'m','m':'m','cm':'cm','ml':'ml','liters':'liter','litres':'liter','liter':'liter','litre':'liter','bytes':'byte','byte':'byte','mb':'MB','gb':'GB'}
currencyPattern=r'(?:USD|EUR|GBP|CAD|AUD|JPY|CHF|CNY|INR|[$€£¥])'
numericPattern=re.compile(rf'(?<![\w.,])(?P<prefixSign>[+−-])?(?P<currency>{currencyPattern})?\s*(?P<number>{numberToken})(?!\d|[.,]\d)(?P<suffix>(?:\s*[-‐‑]\s*|\s*)(?:percentage\s+points?|percent|%|{currencyPattern}|'+ '|'.join(sorted(units,key=len,reverse=True))+r')\b|\s*%)?',re.I)
excludedHeads=set('another other team time way hand moment thing day option hundred thousand million'.split())
functionWords=set('i we you the a an is are was were be been have has had do did can could will shall may might plan planning to intend send share submit deliver provide bring receive received need needs takes take cost costs estimated estimate remains remain return due at on by before after until since in of for with and or but it please now still scheduled ready starts start finish finishes from'.split())
functionWords.update({'expected','anticipated'})
personHeads={'employee':'staff','employees':'staff','colleague':'staff','colleagues':'staff','idea':'idea','ideas':'idea','concept':'idea','concepts':'idea'}
associationBoundary=r';|\b(?:and|but|whereas)\b|,\s+(?=[A-Za-z])'


@dataclass(frozen=True)
class NumericalEvidence:
    excerpt: str
    startOffset: int
    endOffset: int
    value: str
    valueType: str
    currency: str
    unit: str
    precision: int | None
    subject: str
    action: str
    passage: str
    passageStart: int
    passageEnd: int
    ambiguous: bool=False
    entities: tuple[str,...]=()

    def key(self):
        # Versions/IDs retain their spelling; percentages explicitly allow 3.50%.
        precision=self.precision if self.valueType in {'amount','measurement','quantity'} else None
        return (self.valueType,self.value,self.currency,self.unit,precision)


def writtenValue(raw):
    # Reject malformed sequences rather than adding arbitrary adjacent words.
    words=re.split(r'[ -]+',raw.lower())
    for previous,current in zip(words,words[1:]):
        if previous in smallNumbers and current in smallNumbers:return None
        if previous in tensNumbers and current in tensNumbers:return None
        if previous in tensNumbers and current in smallNumbers and smallNumbers[current]>=10:return None
    total=0;group=0
    for word in re.split(r'[ -]+',raw.lower()):
        if word=='and':continue
        if word in smallNumbers:group+=smallNumbers[word]
        elif word in tensNumbers:group+=tensNumbers[word]
        elif word=='hundred':group=(group or 1)*100
        elif word in {'thousand','million'}:total+=group*(1000 if word=='thousand' else 1000000);group=0
        else:return None
    return str(total+group)


def canonicalNumber(raw):
    if re.search(r'[a-z]',raw,re.I):return writtenValue(raw)
    try:return format(Decimal(raw.replace(',','').replace('−','-')).normalize(),'f')
    except InvalidOperation:return None


def subjectTokens(text):
    words=re.findall(r"[a-z]+",text.lower())
    return tuple(personHeads.get(word,word[:-1] if word.endswith('s') and not word.endswith('ss') else word) for word in words if word not in functionWords)


def localAssociation(passage,start,end,timing=False):
    """Only explicit local nouns/labels; no inferred aliases or entity ontology."""
    # Conjunctions delimit associations but never change the general splitter.
    left=list(re.finditer(associationBoundary,passage[:start],re.I))
    right=re.search(associationBoundary,passage[end:],re.I)
    begin=left[-1].end() if left else 0
    finish=end+right.start() if right else len(passage)
    segment=passage[begin:finish]
    if timing:
        clean=timingPattern.sub(' ',segment)
        clean=re.sub(r'\b(?:last|next|this|immediately|shortly|right)\b',' ',clean,flags=re.I)
        return ' '.join(subjectTokens(clean))
    before=passage[begin:start];after=passage[end:finish]
    label=re.search(r'([A-Za-z][\w ]{0,70}):\s*$',before)
    if label:return ' '.join(subjectTokens(label.group(1)))
    head=re.match(r'\s+([A-Za-z]+)(?:\s+([A-Za-z]+))?',after)
    if head and head.group(1).lower() not in functionWords and not (head.group(1).lower()=='period' and re.search(r'(?:hour|day|week|month|year)s?$',passage[start:end],re.I)):
        words=[head.group(1)]
        if head.group(1).lower() in {'team','staff','project'} and head.group(2):words.append(head.group(2))
        return ' '.join(subjectTokens(' '.join(words)))
    clean=numericPattern.sub(' ',segment)
    clean=timingPattern.sub(' ',clean)
    # Duration-wrapper nouns add no entity identity; values and units remain
    # in the evidence key, so this never equates different durations.
    if re.search(r'[-‐‑\s](?:hours?|days?|weeks?|months?|years?)\b',passage[start:end],re.I):
        clean=re.sub(r'\bperiod\b',' ',clean,flags=re.I)
    return ' '.join(subjectTokens(clean))


def localAction(passage,start,end):
    """Bounded explicit measurement operations, not general action inference."""
    left=list(re.finditer(associationBoundary,passage[:start],re.I))
    right=re.search(associationBoundary,passage[end:],re.I)
    segment=passage[left[-1].end() if left else 0:end+right.start() if right else len(passage)]
    operations={'send':'send','sent':'send','receive':'receive','received':'receive','order':'order','ordered':'order','sell':'sell','sold':'sell','purchase':'purchase','purchased':'purchase','ship':'ship','shipped':'ship','allocate':'allocate','allocated':'allocate','measure':'measure','measured':'measure'}
    found={operations[match.group().lower()] for match in re.finditer(r'\b(?:'+ '|'.join(operations)+r')\b',segment,re.I)}
    return next(iter(found)) if len(found)==1 else ''


def timingValue(raw):
    value=raw.lower().strip()
    clock=re.fullmatch(rf'({clockPattern})(?:\s+({zonePattern}))?',raw,re.I)
    if clock:
        pieces=re.search(r'(\d{1,2})(?::(\d{2}))?\s*([ap])?',clock.group(1),re.I)
        hour=int(pieces.group(1));minute=int(pieces.group(2) or 0)
        if pieces.group(3):hour=hour%12+(12 if pieces.group(3).lower()=='p' else 0)
        return f'{hour:02d}:{minute:02d}'+(' '+clock.group(2).upper() if clock.group(2) else ''),'clock',False
    for i,month in enumerate(months,1):
        if month.lower() in value:
            digits=re.findall(r'\d+',value)
            return (digits[1]+'-' if len(digits)>1 else '--')+f'{i:02d}-{int(digits[0]):02d}','date',False
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}',value):return value,'date',False
    if '/' in value:return value,'date',True  # Never guess locale.
    return re.sub(r'\s+',' ',value),'relative' if re.search(r'\b(?:meeting|review|approval|launch|deadline)\b',value) else 'weekday',False


def recognizeNumericalTiming(text):
    records=[]
    for span in splitPassagesWithOffsets(text):
        passage=span.passageText;occupied=[]
        def add(start,end,value,kind,currency='',unit='',precision=None,ambiguous=False):
            excerpt=passage[start:end];subject=localAssociation(passage,start,end,kind in {'weekday','date','clock','relative'})
            action=subject if kind in {'weekday','date','clock','relative'} else localAction(passage,start,end)
            records.append(NumericalEvidence(excerpt,span.startOffset+start,span.startOffset+end,value,kind,currency,unit,precision,subject,action,passage,span.startOffset,span.endOffset,ambiguous))
            occupied.append((start,end))
        listMarker=re.match(r'\s*(?:\(\d+\)|\d+[.)])\s+',passage)
        if listMarker:occupied.append((listMarker.start(),listMarker.end()))
        for match in timingPattern.finditer(passage):
            value,kind,ambiguous=timingValue(match.group())
            # Preserve governing preposition and relative specificity independently
            # of display formatting. No current-clock reference enters this key.
            modifier=re.search(r'\b(?:(?:immediately|shortly|right)\s+)?(?:by|before|after|on|at|until|since|from|to)\s*$',passage[:match.start()],re.I)
            start=modifier.start() if modifier else match.start()
            if modifier:value=modifier.group().strip().lower()+':'+value
            add(start,match.end(),value,kind,ambiguous=ambiguous)
        # Treat explicit versions/identifiers atomically, outside quantities.
        for match in re.finditer(r'\b(?:version\s+|v)(\d+(?:\.\d+)+|\d+)\b|\b(?:ID|ticket|reference|build)\s*(?:[:#]\s*)?([A-Za-z]*-?\d[\w.-]*)|\b[A-Za-z]{2,}[-_]\d[\w.-]*|\b\d+(?:\.\d+){2,}\b',passage,re.I):
            if any(a<match.end() and match.start()<b for a,b in occupied):continue
            end=match.end()
            while end>match.start() and passage[end-1] in '.-':end-=1
            add(match.start(),end,passage[match.start():end].lower(),'identifier')
        for match in numericPattern.finditer(passage):
            start=match.start();end=match.end()
            while start<end and passage[start].isspace():start+=1
            while end>start and passage[end-1].isspace():end-=1
            if end<len(passage) and (passage[end].isalnum() or passage[end]=='_'):continue
            if any(a<end and start<b for a,b in occupied):continue
            if re.match(r'^\s*$',passage[:start]) and re.match(r'[.)]\s',passage[end:]):continue
            raw=match.group('number');value=canonicalNumber(raw)
            if value is None:continue
            if match.group('prefixSign'):
                if raw[0] in '+−-':continue
                value=canonicalNumber(match.group('prefixSign')+value)
            suffix=(match.group('suffix') or '').strip().lstrip('-‐‑').strip();currency=(match.group('currency') or '')
            if re.fullmatch(currencyPattern,suffix,re.I):currency=suffix;suffix=''
            currency=currency.upper() if currency.isalpha() else currency
            unit=units.get(suffix.lower(),'')
            if currency:kind='amount'
            elif suffix.lower().startswith('percentage point'):kind='percentagePoints'
            elif suffix.lower() in {'%','percent'}:kind='percentage'
            elif unit:kind='measurement'
            else:kind='quantity'
            head=re.match(r'\s+([A-Za-z]+)',passage[end:])
            isWord=bool(re.search('[a-z]',raw,re.I))
            # Bare prose number-words need a plausible noun phrase; idioms,
            # names and singular one-team rhetoric do not establish a quantity.
            if isWord and kind=='quantity':
                labelled=bool(re.search(r'\b(?:count|total|number|quantity|amount)\s*(?:is|:|=)\s*$',passage[:start],re.I))
                if not labelled and (not head or head.group(1).lower() in functionWords or (value=='1' and head.group(1).lower() in excludedHeads)):continue
                if head and head.group(1)[0].isupper():continue
            precision=len(raw.split('.')[-1]) if '.' in raw and not isWord else None
            add(start,end,value,kind,currency,unit,precision,ambiguous=suffix.lower()=='m')
    return sorted(records,key=lambda item:item.startOffset)


def isTiming(item):return item.valueType in {'date','clock','weekday','relative'}


def evidenceCategory(source,output):
    item=source or output
    if isTiming(item):return 'deadlineChange' if item.valueType=='date' else 'timingChanged'
    words=any(re.search(r'\b(?:'+ '|'.join(smallNumbers)+r'|'+ '|'.join(tensNumbers)+r')\b',entry.excerpt,re.I) for entry in (source,output) if entry)
    return 'quantityChanged' if words else 'numericalChange'


def reviewNumericalTiming(original,adapted,confirmedTexts=()):
    sources=recognizeNumericalTiming(original);outputs=recognizeNumericalTiming(adapted)
    confirmed=[item for text in confirmedTexts if text.strip() for item in recognizeNumericalTiming(text)]
    # Confirmed context is separate authority; never concatenate fields into a
    # manufactured number/date. Existing original requirements are not erased.
    # Lazy import avoids the tokenizer dependency cycle. Both numerical and
    # contextual checks consume the same exact-span parent subject bindings.
    from .contextualEvidence import contextualClauses,evidenceForSpan,evidenceEntities
    def bind(records,text):
        clauses=contextualClauses(text);bound=[]
        for item in records:
            clause=evidenceForSpan(clauses,item.startOffset,item.endOffset)
            names=evidenceEntities(clause) if clause else set()
            if len(names)==1:
                bound.append(replace(item,subject='entity:'+next(iter(names)),entities=tuple(sorted(names))))
            else:bound.append(item)
        return bound
    sources=bind(sources,original);outputs=bind(outputs,adapted)
    def compatible(a,b):return not (a.entities and b.entities and a.entities!=b.entities)
    findings=[];remaining=list(outputs)
    def add(source,output,uncertain=False):
        category=evidenceCategory(source,output)
        if source and output:
            s=source.passage;o=output.passage
        else:
            entry=source or output
            # Local noun evidence for an unmatched quantity; all slices verbatim.
            text=original if source else adapted
            if source in confirmed:text=next((t for t in confirmedTexts if source.excerpt in t),original)
            tail=text[entry.endOffset:]
            noun=re.match(r'\s+[A-Za-z]+',tail) if entry.valueType=='quantity' else None
            quote=entry.excerpt+(noun.group() if noun else '')
            s=quote if source else '';o=quote if output else ''
        explanation=('Numerical or timing associations are ambiguous; compare the quantities, subjects and actions.' if uncertain else 'A numerical value, unit, currency or timing relationship may have changed. Verify its source meaning and association.')
        finding=Finding(category=category,severity='warning',explanation=explanation,sourceEvidence=s,generatedText=o)
        findings.append(finding)
        # Keep the legacy general numerical warning for changed calendar dates.
        if category=='deadlineChange':findings.append(Finding(category='numericalChange',severity='warning',explanation='A calendar date component may have changed; verify the exact date and action.',sourceEvidence=s,generatedText=o))
    # "Both" is a contextual restatement of an explicit two, not a new count
    # when reviewing options. It cannot independently authorize any quantity.
    def bothReferences(text,other):
        if not any(item.value=='2' and item.valueType=='quantity' for item in other):return []
        references=[]
        for span in splitPassagesWithOffsets(text):
            for match in re.finditer(r'\bboth\b',span.passageText,re.I):
                subject=localAssociation(span.passageText,match.start(),match.end())
                if any(item.value=='2' and item.subject==subject for item in other):
                    references.append(NumericalEvidence(match.group(),span.startOffset+match.start(),span.startOffset+match.end(),'2','quantity','','',None,subject,'',span.passageText,span.startOffset,span.endOffset))
        return references
    sources+=bothReferences(original,outputs)
    remaining+=bothReferences(adapted,sources)
    matched=[]
    for source in sources:
        same=[item for item in remaining if item.key()==source.key() and item.subject==source.subject and not (item.action and source.action and item.action!=source.action) and not item.ambiguous and not source.ambiguous]
        if same:
            output=same[0];remaining.remove(output);matched.append(source)
            repeatedAssociation=sum(item.subject==source.subject and item.action==source.action and item.valueType==source.valueType and not re.match(r'\s*(?:these|those|the same)\b',item.passage,re.I) for item in sources)>1
            if repeatedAssociation and source.passage!=output.passage and source.passage not in adapted:
                add(source,output,True)
            continue
        # Unchanged ambiguous date spelling is safe only as literal preservation.
        literal=[item for item in remaining if item.excerpt==source.excerpt and item.subject==source.subject and item.key()==source.key() and not (item.action and source.action and item.action!=source.action)]
        if literal:remaining.remove(literal[0]);matched.append(source);continue
        # Explicit anaphoric repetition can refer back to an already represented
        # count. Identical independent assertions are not assumed coreferential.
        if re.match(r'\s*(?:these|those|the same)\b',source.passage,re.I) and any(item.key()==source.key() and item.subject==source.subject for item in matched):continue
        candidates=[item for item in remaining if item.subject and item.subject==source.subject and (isTiming(item)==isTiming(source)) and (item.valueType==source.valueType or not isTiming(source)) and not (item.action and source.action and item.action!=source.action)]
        if len(candidates)==1:
            output=candidates[0];remaining.remove(output);add(source,output,source.ambiguous or output.ambiguous);continue
        # A single same-value item may be a wording/association change. Retain a
        # review warning rather than authorizing an arbitrary entity swap.
        candidates=[item for item in remaining if item.key()==source.key() and compatible(source,item)]
        if len(candidates)==1:
            output=candidates[0];remaining.remove(output);add(source,output,True);continue
        single=[item for item in remaining if item.valueType==source.valueType and compatible(source,item)]
        if len(single)==1 and len([item for item in sources if item.valueType==source.valueType])==1:
            output=single[0];remaining.remove(output);add(source,output,True);continue
        add(source,None,bool(candidates))
    def contextKey(item):return (item.valueType,item.value.split(':',1)[1] if isTiming(item) and re.match(r'^(?:on|at|by|before|after|until|since):',item.value) else item.value,item.currency,item.unit)
    for output in remaining:
        if not any(contextKey(output)==contextKey(item) for item in confirmed):add(None,output)
    for source in confirmed:
        if not any(contextKey(source)==contextKey(item) for item in outputs):add(source,None)
    return findings
