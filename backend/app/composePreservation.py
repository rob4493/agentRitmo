"""Compose-only fidelity warnings. Lexical checks never establish semantic equivalence."""
import re
from collections import Counter
from .emailSchemas import Finding
from .textPassages import splitPassagesWithOffsets
from .warningIdentity import WarningAccumulator
from .numericalTiming import recognizeNumericalTiming,reviewNumericalTiming,isTiming
from .contextualPreservation import reviewContextualCommitments,reviewContextualConditions,reviewIdentity,reviewContextualStatus


# Retained unchanged for isolated evaluation imports; production comparisons
# use the clause-local contextual services below.
completedPattern = r'\b(?:have|has|had)\s+(?:already\s+)?(?:sent|booked|approved|agreed|confirmed|completed|scheduled|arranged|delivered)\b'
pendingPattern = r"\b(?:pending|preliminary|estimated|proposed|unconfirmed|under review)\b|\bhaven['’]t\s+(?:yet\s+)?(?:agreed|booked|approved|confirmed)\b"
confirmedPattern = r'\b(?:is|are|was|were|has been|have been)\s+(?:now\s+)?(?:approved|confirmed|final|finalized|finalised|resolved|completed|booked)\b'
severityPattern = r'\b(?:critical|severe|urgent|mandatory|high[- ]priority)\b'


def quantities(text: str) -> set[str]:
    """Compatibility view only; preservation uses occurrence-aware records."""
    return {item.value for item in recognizeNumericalTiming(text) if not isTiming(item) and item.valueType!='identifier'}


def timeMarkers(text: str) -> set[str]:
    return {item.value for item in recognizeNumericalTiming(text) if isTiming(item)}


def reviewAdaptationFidelity(original: str, adapted: str, existing: list[Finding],confirmedTexts=()) -> list[Finding]:
    findings=[]
    accumulator=WarningAccumulator(original,adapted)
    for finding in existing:accumulator.add(finding)
    sourceOccurrence=None;outputOccurrence=None
    def add(category, explanation, source='', output='',issueKey=None):
        candidate=Finding(category=category,severity='warning',explanation=explanation,sourceEvidence=source,generatedText=output)
        if accumulator.add(candidate,sourceOccurrence if source else None,outputOccurrence if output else None,issueKey):findings.append(candidate)
    # General and Compose validation share one numerical interpretation. Exact
    # duplicate results from the already-run general validator are not re-added;
    # independent occurrences produced inside that pass remain intact.
    existingNumerical={item.model_dump_json() for item in existing}
    findings.extend(item for item in reviewNumericalTiming(original,adapted,confirmedTexts) if item.model_dump_json() not in existingNumerical)
    existingShared=Counter(item.model_dump_json() for item in existing)
    for item in reviewContextualCommitments(original,adapted)+reviewContextualConditions(original,adapted)+reviewIdentity(original,adapted)+reviewContextualStatus(original,adapted):
        identity=item.model_dump_json()
        if existingShared[identity]:
            existingShared[identity]-=1
            continue  # Same comparison already ran; preserve its multiplicity.
        add(item.category,item.explanation,item.sourceEvidence,item.generatedText)
    sourceOccurrence=None
    for outputSpan in splitPassagesWithOffsets(adapted):
        output=outputSpan.passageText
        outputOccurrence=(outputSpan.startOffset,outputSpan.endOffset)
        match=re.search(severityPattern,output,re.I)
        if match and not re.search(r'\b'+re.escape(match.group())+r'\b',original,re.I):
            add('addedSeverity','A severity or urgency label was introduced without the same wording in the source. Verify whether that stronger characterization is intended.',output=output,issueKey='severityAddition')
    return findings
