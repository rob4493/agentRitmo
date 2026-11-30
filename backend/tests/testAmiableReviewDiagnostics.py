"""Focused diagnostic regressions, preserving existing validators."""
import pytest
from app.composeAdaptation import ComposeValidationRequest,validateAdaptedResponse
from app.composePreservation import quantities

status='Management is considering flexible arrival times, but no changes have been approved.'
statusParaphrase='While management is currently looking into flexible arrival times, no changes have been officially approved yet.'
offer='I can provide an update afterward if needed.'
offerParaphrase='I can follow up with you afterward if anything needs attention.'
def findings(source,output):
    return validateAdaptedResponse(ComposeValidationRequest(originalDraft=source,improvedDraft=output,audience={'group':'Reader','technicalBackground':'','preferences':'','communicationObjectives':'','requiredDetails':''})).findings

def testEquivalentFiveNounsShouldNotWarn():
    source='Five employees have raised concerns.';output='Five colleagues have shared their concerns.'
    assert quantities(source)==quantities(output)=={'5'}
    assert not any(item.category in {'quantityChanged','numericalChange'} for item in findings(source,output))


def testSameRecognizedQuantityDoesNotWarn():
    assert not any(item.category in {'quantityChanged','numericalChange'} for item in findings('Five employees raised concerns.','Five employees shared concerns.'))

def testStatusParaphraseWarningAnchorsStatusNotFollowupCondition():
    warnings=findings(status+' '+offer,statusParaphrase+' '+offerParaphrase)
    qualifications=[item for item in warnings if item.category=='qualificationChanged']
    assert qualifications and all(item.sourceEvidence==status for item in qualifications)
    # This assertion verifies only status warning provenance, not follow-up condition equivalence.

def testChangedConditionScopeNeedsReview():
    matches=[item for item in findings(offer,offerParaphrase) if item.category=='conditionChanged']
    assert matches and any(item.sourceEvidence==offer and item.generatedText==offerParaphrase for item in matches)


def testRemovedConditionStillWarnsWhenNotGloballySuppressed():
    assert any(item.category=='conditionChanged' for item in findings(offer,'I can provide an update afterward.'))

def testRealQuantityAndApprovalChangesStillWarn():
    warnings=findings('Five employees raised concerns. '+status,'Six employees raised concerns. Management has approved flexible arrival times.')
    assert any(item.category=='quantityChanged' for item in warnings)
    matches=[item for item in warnings if item.category=='decisionStatusChanged']
    assert matches and any(item.sourceEvidence==status and item.generatedText=='Management has approved flexible arrival times.' for item in matches)
