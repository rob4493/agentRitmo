"""Warning identity/isolation tests; detectors and semantic accuracy are separate."""
from unittest.mock import patch
import json
import pytest
from app.emailSchemas import Finding
from app.composePreservation import reviewAdaptationFidelity
from app.composeAdaptation import ComposeValidationRequest,ComposeRequest,validateAdaptedResponse,adaptResponse
from app.providers.ollamaProvider import OllamaProvider


def finding(category,source='',output='',explanation='Review this issue.'):
    return Finding(category=category,severity='warning',explanation=explanation,sourceEvidence=source,generatedText=output)

def validate(source,output):return validateAdaptedResponse(ComposeValidationRequest(originalDraft=source,improvedDraft=output))

def testTwoRemovedConditionsHaveIndependentExactEvidence():
    source='I can send the quote if needed.\nI can share the report if you want.'
    output='I can send the quote.\nI can share the report.'
    warnings=[item for item in validate(source,output).findings if item.category=='conditionChanged']
    assert len(warnings)==2
    assert [(item.sourceEvidence,item.generatedText) for item in warnings]==list(zip(source.splitlines(),output.splitlines()))


def testBookingQualificationDoesNotMaskQuoteCondition():
    source='No booking has been made.\nI can send the quote if needed.'
    output='The booking has not been made.\nI can send the quote.'
    warnings=validate(source,output).findings
    assert any(item.category=='qualificationChanged' and item.sourceEvidence=='No booking has been made.' for item in warnings)
    assert any(item.category=='conditionChanged' and item.sourceEvidence=='I can send the quote if needed.' and item.generatedText=='I can send the quote.' for item in warnings)


def testUnrelatedNumericWarningDoesNotMaskWordQuantityWarning():
    source='The cost is $500. Three prototypes remain.';output='The cost is $600. Prototypes remain.'
    warnings=validate(source,output).findings
    assert any(item.category=='numericalChange' for item in warnings)
    assert any(item.category=='quantityChanged' for item in warnings)


def testExactDuplicateRequiresActualUniqueEvidence():
    from app.warningIdentity import deduplicateFindings
    source='I plan to send the report.';output='I will send the report.'
    item=finding('unsupportedCommitment',source,output)
    assert len(deduplicateFindings(source,output,[item,item.model_copy()]))==1


def testEquivalentCommitmentKeepsExistingWarning():
    source='I plan to send the report.';output='I will send the report.'
    existing=[finding('unsupportedCommitment',source,output)]
    assert reviewAdaptationFidelity(source,output,existing)==[]
    assert len(existing)==1


def testSameOutputDifferentSourceIsNotEquivalent():
    source='I plan to send the report. I can bring the draft.';output='I will send the report.'
    unrelated=finding('unsupportedCommitment','I can bring the draft.',output)
    result=reviewAdaptationFidelity(source,output,[unrelated])
    assert any(item.category=='commitmentStrengthChanged' and item.sourceEvidence=='I plan to send the report.' for item in result)


def testDifferentIssuesWithinOnePassageRemain():
    source='I plan to send 4 reports.';output='I will send 5 reports.'
    result=validate(source,output).findings
    assert any(item.category=='numericalChange' for item in result)
    assert any(item.category=='unsupportedCommitment' for item in result)


def testRepeatedIdenticalPassagesAreNotCollapsed():
    sentence='I can send the quote if needed.';changed='I can send the quote.'
    warnings=[item for item in validate(sentence+'\n'+sentence,changed+'\n'+changed).findings if item.category=='conditionChanged']
    assert len(warnings)==2 and all(item.sourceEvidence==sentence and item.generatedText==changed for item in warnings)

@pytest.mark.parametrize('source,output',[
 ('',''),('Missing source.','Missing output.'),('I plan to send the report.',''),
])
def testInsufficientEvidenceIsRetained(source,output):
    from app.warningIdentity import deduplicateFindings
    item=finding('unsupportedCommitment',source,output)
    assert len(deduplicateFindings('I plan to send the report.','I will send the report.',[item,item.model_copy()]))==2


def testIdenticalExplanationsDoNotCollapseDifferentEvidence():
    from app.warningIdentity import deduplicateFindings
    source='I plan to send the report. I plan to bring the draft.';output='I will send the report. I will bring the draft.'
    a=finding('unsupportedCommitment','I plan to send the report.','I will send the report.')
    b=finding('unsupportedCommitment','I plan to bring the draft.','I will bring the draft.')
    assert deduplicateFindings(source,output,[a,b])==[a,b]


def testMissingCounterpartDoesNotSuppressCondition():
    source='I can send the quote if needed.';output='I can send the quote.'
    existing=[finding('qualificationChanged',source)]
    assert any(item.category=='conditionChanged' for item in reviewAdaptationFidelity(source,output,existing))


def testMultipleActionsAreNotAssumedEquivalent():
    from app.warningIdentity import deduplicateFindings
    source='I plan to send the report and I can bring the draft.';output='I will send the report and I will bring the draft.'
    items=[finding('unsupportedCommitment',source,output),finding('commitmentStrengthChanged',source,output)]
    assert len(deduplicateFindings(source,output,items))==2


def testRepeatedUnknownExistingEvidenceIsNotAssignedToOccurrence():
    from app.warningIdentity import deduplicateFindings
    source='I plan to send the report.\nI plan to send the report.';output='I will send the report.\nI will send the report.'
    item=finding('unsupportedCommitment','I plan to send the report.','I will send the report.')
    assert len(deduplicateFindings(source,output,[item,item.model_copy()]))==2


def testStableOrderingAndInitialEditedPaths():
    source='I can send the quote if needed. I can share the report if you want.';output='I can send the quote. I can share the report.'
    request=ComposeRequest(originalDraft=source,targetStyle='Driver',audience={'group':'Team'})
    provider=OllamaProvider('http://127.0.0.1:11434','qwen3.5:4b')
    with patch.object(provider,'chat',return_value=json.dumps({'adaptedDraft':output,'styleAdjustments':[]})) as chat:
        initial=adaptResponse(request,provider)
    chat.assert_called_once();revalidation=validate(source,output)
    assert initial.validation==revalidation
    assert revalidation==validate(source,output)
    assert initial.validation.status=='reviewRequired'
    conditions=[item for item in initial.validation.findings if item.category=='conditionChanged']
    assert len(conditions)==2
    # Summary text can collapse explanations, but structured evidence must retain both.
    assert initial.preservationWarnings.count(conditions[0].explanation)==1


def testLegitimateParaphraseControls():
    source='I can send the quote if needed.';output='If needed, I can send the quote.'
    assert not [item for item in validate(source,output).findings if item.category=='conditionChanged']


def testPairedEquivalentConditionCanBeDeduplicated():
    from app.warningIdentity import deduplicateFindings
    source='I can send the quote provided that you approve.';output='I can send the quote.'
    items=[finding('qualificationChanged',source,output),finding('conditionChanged',source,output)]
    assert deduplicateFindings(source,output,items)==items[:1]


def testSameQuotedPassageCanContainDistinctConditions():
    from app.warningIdentity import deduplicateFindings
    source='I can send if needed and I can help if requested.';output='I can send and I can help.'
    item=finding('conditionChanged',source,output)
    assert len(deduplicateFindings(source,output,[item,item.model_copy()]))==2


def testDifferentSeveritiesAndMethodsAreNotSuppressed():
    from app.warningIdentity import deduplicateFindings
    source='I plan to send the report.';output='I will send the report.'
    item=finding('unsupportedCommitment',source,output)
    assert len(deduplicateFindings(source,output,[item,item.model_copy(update={'severity':'error'}),item.model_copy(update={'reviewMethod':'semanticModel'})]))==3


def testUniqueDigitChangeDoesNotAddRedundantQuantityWarning():
    warnings=validate('There are 4 reports.','There are 5 reports.').findings
    assert len([item for item in warnings if item.category in {'numericalChange','quantityChanged'}])==1


def testFullyMissingEvidenceDoesNotDisappearDuringComposition():
    from app.emailSchemas import ValidationResult
    item=finding('conditionChanged')
    with patch('app.composeAdaptation.validateMeaning',return_value=ValidationResult(findings=[item,item.model_copy()])):
        result=validate('Hello.','Hello.')
    assert len(result.findings)==2
