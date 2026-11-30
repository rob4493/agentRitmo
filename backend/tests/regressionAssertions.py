"""Test-only evidence assertions; generic wording alarms are not material detection."""
from app.composeAdaptation import ComposeValidationRequest,validateAdaptedResponse

wordingCategories={'sourcePassageChanged','unsupportedOrReworded'}
def validatePair(source,adapted,incoming=''):
    return validateAdaptedResponse(ComposeValidationRequest(originalDraft=source,improvedDraft=adapted,receivedEmail=incoming)).findings

def requireFinding(findings,category,source=None,adapted=None):
    matches=[item for item in findings if item.category==category]
    assert matches,f'No {category}; got {[item.category for item in findings]}'
    if source is not None:matches=[item for item in matches if item.sourceEvidence==source]
    assert matches,f'{category} did not identify the expected original passage'
    if adapted is not None:matches=[item for item in matches if item.generatedText==adapted]
    assert matches,f'{category} did not identify the expected adapted passage'
    return matches

def requireNoTargetedWarnings(findings):
    assert not [item for item in findings if item.category not in wordingCategories]
