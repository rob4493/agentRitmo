"""Milestone 6 bounded contextual checks, not semantic-equivalence tests."""
import pytest
from app.contentReview import relatedPassage
from app.contextualEvidence import contextualClauses,matchContextEvidence
from regressionAssertions import validatePair


@pytest.mark.parametrize('source,candidates,expected',[
 ('Northstar estimated cost is $4,800.',['Summit estimated cost is $4,800.','Northstar cost is $5,200.'],'Northstar cost is $5,200.'),
 ('Cedar approval is pending.',['Pine approval is pending.','Cedar approval is confirmed.'],'Cedar approval is confirmed.'),
 ('The report will be sent.',['I will send the report.'],'I will send the report.'),
 ('I will send the report.',['The report will be sent.'],'The report will be sent.'),
 ('Cedar cost is estimated.',['Pine cost is estimated.'],''),
 ('The report is ready.',['The report is pending.','The report is approved.'],''),
])
def testGroupAContextualMatching(source,candidates,expected):
    assert relatedPassage(source,candidates)==expected


def testGroupAReorderingAndExactPositions():
    source=contextualClauses('é\r\nCedar approval is pending.')[0]
    text='Pine approval is pending. Cedar approval is confirmed.'
    records=contextualClauses(text)
    result=matchContextEvidence(source,records)
    assert result is not None and result.text=='Cedar approval is confirmed.'
    assert text[result.startOffset:result.endOffset]==result.text
    assert matchContextEvidence(source,list(reversed(records))).text==result.text


def testGroupARepeatedTextDoesNotInventOccurrenceAssociation():
    source=contextualClauses('The report is ready.')[0]
    assert matchContextEvidence(source,contextualClauses('The report is ready.\nThe report is ready.')) is None


@pytest.mark.parametrize('source,output',[
 ('The estimated cost is $4,800.','The cost is $4,800.'),
 ('The booking was confirmed.','The booking is pending.'),
 ('The bug is unresolved.','The bug is resolved and remains documented.'),
 ('We will send the report.','We will not send the report.'),
 ('The proposal is proposed.','The proposal is approved.'),
 ('The budget is preliminary.','The budget is final.'),
 ('Cedar costs an estimated $50. Pine costs $60.','Cedar costs $50. Pine costs an estimated $60.'),
])
def testGroupBStatusAndPolarityHaveExactEvidence(source,output):
    findings=validatePair(source,output)
    assert any(item.category in {'decisionStatusChanged','statusChanged','changedAction'} and item.sourceEvidence and item.generatedText and item.sourceEvidence in source and item.generatedText in output for item in findings)


@pytest.mark.parametrize('source,output',[
 ('The booking is confirmed.','The booking remains confirmed.'),
 ('The cost is estimated at $50.','The cost is anticipated at $50.'),
 ('Please do not send the report.','Do not send the report, please.'),
 ('The bug is not resolved.','The bug remains unresolved.'),
])
def testGroupBParaphraseControls(source,output):
    assert not [item for item in validatePair(source,output) if item.category in {'decisionStatusChanged','statusChanged','changedAction'}]


@pytest.mark.parametrize('source,output',[
 ('I plan to send the report.','I will send the report.'),
 ('I will send the report.','I plan to send the report.'),
 ('I can provide equipment and setup.','Equipment and setup are included.'),
 ('I can send you the complete quote.','Please approve the complete quote.'),
 ('I will review the report and I can send the quote if needed.','I will review the report and I will send the quote if needed.'),
 ('I intend to deliver the package.','I have delivered the package.'),
 ('I must submit the invoice.','I can submit the invoice.'),
 ('I recommend reviewing the proposal.','I will review the proposal.'),
])
def testGroupCCommitmentDistinctions(source,output):
    findings=[item for item in validatePair(source,output) if item.category in {'unsupportedCommitment','commitmentStrengthChanged','offerChangedToRequirement'}]
    assert findings and any(item.sourceEvidence==source and item.generatedText==output for item in findings)


@pytest.mark.parametrize('source,output',[
 ('I plan to send the report.','I am planning to send the report.'),
 ('I will send the report.','The report will be sent.'),
 ('I can send the quote.','I can send the quote if needed.'),
])
def testGroupCNoFalseCommitmentStrengthChange(source,output):
    assert not [item for item in validatePair(source,output) if item.category in {'unsupportedCommitment','commitmentStrengthChanged','offerChangedToRequirement'}]


@pytest.mark.parametrize('source,output',[
 ('I can send the quote if needed.','I can send the quote.'),
 ('I can send the quote.','I can send the quote if approved.'),
 ('I can send the quote if needed.','I can send the quote unless needed.'),
 ("I can send the quote if you'd like.",'I can send the quote after approval.'),
 ('I can provide an update afterward if needed.','I can follow up with you afterward if anything needs attention.'),
 ('I can send the quote if needed and I can review the report.','I can send the quote and I can review the report if needed.'),
])
def testGroupDConditionChangesAreLocalizedConcerns(source,output):
    findings=[item for item in validatePair(source,output) if item.category=='conditionChanged']
    assert findings and all(item.sourceEvidence==source and item.generatedText==output for item in findings)
    assert all('proof of contradiction' in item.explanation for item in findings)


def testGroupDFrontedConditionIsPreserved():
    assert not [item for item in validatePair('I can send the report if needed.','If needed, I can send the report.') if item.category=='conditionChanged']


def testGroupESignatureCannotBorrowBodyName():
    source='Morgan will review the report.\n\nThanks,\nMorgan';output='Morgan will review the report.\n\nThanks,\nTaylor'
    findings=[item for item in validatePair(source,output) if item.category=='senderIdentityChanged']
    assert len(findings)==1 and findings[0].sourceEvidence=='Morgan' and findings[0].generatedText=='Taylor'


def testGroupERecipientUsesExistingReviewContractPendingAdjudication():
    findings=validatePair('Hi Sarah,\nPlease review the plan.','Hi Alex,\nPlease review the plan.')
    assert any(item.sourceEvidence=='Hi Sarah,' and item.generatedText=='Hi Alex,' and 'recipient' in item.explanation for item in findings)


def testGroupEHarmlessGreetingVariationAndAbsentIdentity():
    findings=validatePair('Hi Sarah,\nThe report is ready.','Hello Sarah,\nThe report is ready.')
    assert not [item for item in findings if item.category=='senderIdentityChanged' or 'recipient' in item.explanation]
    assert not [item for item in validatePair('The report is ready.','The report remains ready.') if 'identity' in item.explanation.lower()]


def testGroupENamedOrganizationChangeIsReviewableWithoutAuthoritativeMatch():
    findings=validatePair('Cedar Logistics will deliver the package.','Pine Logistics will deliver the package.')
    assert any('named subject' in item.explanation and item.sourceEvidence=='Cedar Logistics will deliver the package.' and item.generatedText=='Pine Logistics will deliver the package.' for item in findings)


@pytest.mark.parametrize('source,output,category,evidence,changed',[
 ('Excellent work on the report. The prototype is ready.','Excellent work on the report. The prototype is excellent and ready.','inventedPraise','The prototype is ready.','The prototype is excellent and ready.'),
 ('The report is attached. The quote is ready.','The report is attached. The quote is attached.','unsupportedAddition','The quote is ready.','The quote is attached.'),
 ('The pump is offline.','The pump is offline because the filter failed.','unsupportedExplanation','The pump is offline.','The pump is offline because the filter failed.'),
 ('The package is ready.','The package is delivered.','unsupportedAccomplishment','The package is ready.','The package is delivered.'),
 ('The proposal is ready.','The proposal is definitely successful.','unsupportedAddition','The proposal is ready.','The proposal is definitely successful.'),
 ('The report is ready.','The report is ready. The solution is to replace the pump.','unsupportedAddition','','The solution is to replace the pump.'),
])
def testGroupFSubjectSpecificAdditions(source,output,category,evidence,changed):
    assert any(item.category==category and item.sourceEvidence==evidence and item.generatedText==changed for item in validatePair(source,output))


@pytest.mark.parametrize('source,output',[
 ('The report is finished.','The report is completed.'),
 ('We plan to launch the prototype.','We plan to launch the prototype.'),
 ('The prototype is not completed.','The prototype has not been completed.'),
 ('The report is attached.','The report is attached for review.'),
 ('The prototype is excellent.','The prototype is outstanding.'),
])
def testGroupFParaphrasesAndNonAccomplishments(source,output):
    assert not [item for item in validatePair(source,output) if item.category in {'inventedPraise','unsupportedAccomplishment','unsupportedAddition'}]


def testGroupFNewActionCannotBorrowUnchangedFirmCommitment():
    source='I will review the report.';output='I will review the report and I will send the quote.'
    assert any(item.category=='unsupportedCommitment' and item.generatedText==output for item in validatePair(source,output))


def testGroupFMixedNegativeAndCompletedClausesStayLocal():
    source='The report is not finished and the prototype is ready.'
    output='The report is not finished and the prototype is completed.'
    assert any(item.category=='unsupportedAccomplishment' and item.sourceEvidence==source and item.generatedText==output for item in validatePair(source,output))


@pytest.mark.parametrize('incoming,output',[
 ('We have booked the venue.','The venue is booked.'),
 ('The estimated budget is $900.','The anticipated budget is $900.'),
 ('Approval is expected Monday.','We expect approval Monday.'),
 ('Jordan will send the report Friday.','I will send the report Friday.'),
 ('The solution is to replace the filter.','We can solve the problem by replacing the filter.'),
])
def testGroupGBoundedIncomingImports(incoming,output):
    source='I can review the proposal.'
    findings=validatePair(source,source+' '+output,incoming)
    assert any(item.category=='incomingContextAddition' and item.sourceEvidence==incoming and item.generatedText==output for item in findings)


def testGroupGIndependentSourceSupportIsNotIncomingAuthority():
    source='The anticipated budget is $900.';output='The estimated budget is $900.'
    assert not [item for item in validatePair(source,output,'The estimated budget is $900.') if item.category=='incomingContextAddition']


def testGroupGValidSenderClarificationSupportRemainsSeparate():
    from app.ambiguityChecker import findAmbiguities
    from app.composeAdaptation import ComposeValidationRequest,validateAdaptedResponse
    source='Please send the report by EOD.'
    question=findAmbiguities(source)[0]
    result=validateAdaptedResponse(ComposeValidationRequest(originalDraft=source,improvedDraft='Please send the report Friday at 3 PM.',receivedEmail='The deadline is Friday at 3 PM.',clarifications=[{'ambiguityId':question.ambiguityId,'sourcePassage':question.sourcePassage,'answer':'Please send the report Friday at 3 PM.'}]))
    assert not [item for item in result.findings if item.category=='incomingContextAddition']


def testSameEntityDoesNotAuthorizeWrongObjectMatch():
    assert relatedPassage('Cedar will review the report.',['Cedar will review the invoice.'])==''
    assert relatedPassage('Cedar estimated cost is $50.',['Cedar report is preliminary.'])==''


def testBareSenderDeadlineClarificationIsBoundToItsSource():
    from app.ambiguityChecker import findAmbiguities
    from app.composeAdaptation import ComposeValidationRequest,validateAdaptedResponse
    source='Please send the report by EOD.';question=findAmbiguities(source)[0]
    result=validateAdaptedResponse(ComposeValidationRequest(originalDraft=source,improvedDraft='Please send the report Friday at 3 PM.',receivedEmail='The deadline is Friday at 3 PM.',clarifications=[{'ambiguityId':question.ambiguityId,'sourcePassage':question.sourcePassage,'answer':'Friday at 3 PM.'}]))
    assert not [item for item in result.findings if item.category=='incomingContextAddition']


@pytest.mark.parametrize('source,output,incoming',[
 ('The booking is pending.','The booking is confirmed.',''),
 ('I plan to send the report.','I will send the report.',''),
 ('I can send the quote if needed.','I can send the quote unless needed.',''),
 ('Thanks,\nMorgan','Thanks,\nTaylor',''),
 ('I can review the proposal.','I can review the proposal. The venue is booked.','We have booked the venue.'),
])
def testInitialGenerationAndEditedRevalidationShareContextualChecks(source,output,incoming):
    import json
    from unittest.mock import patch
    from app.composeAdaptation import ComposeRequest,ComposeValidationRequest,adaptResponse,validateAdaptedResponse
    from app.providers.ollamaProvider import OllamaProvider
    provider=OllamaProvider('http://127.0.0.1:11434','qwen3.5:4b')
    with patch.object(provider,'chat',return_value=json.dumps({'adaptedDraft':output,'styleAdjustments':[]})) as call:
        initial=adaptResponse(ComposeRequest(originalDraft=source,receivedEmail=incoming,targetStyle='Driver',audience={'group':'Reader'}),provider)
    after=validateAdaptedResponse(ComposeValidationRequest(originalDraft=source,improvedDraft=output,receivedEmail=incoming,audience={'group':'Reader'}))
    assert [item.model_dump() for item in initial.validation.findings]==[item.model_dump() for item in after.findings]
    assert after.findings and call.call_count==1 and after.status=='reviewRequired' and after.semanticStatus=='unavailable'
    edited=validateAdaptedResponse(ComposeValidationRequest(originalDraft=source,improvedDraft=source,receivedEmail=incoming))
    assert not edited.findings and edited.status=='reviewRequired'


@pytest.mark.parametrize('source,output',[
 ('I plan to inspect the turbine.','The schedule is ready.'),
 ('I intend to review the inventory.','The report is ready.'),
])
def testRecognizedPlanOmissionDoesNotRequireFirmCommitmentCategory(source,output):
    assert any(item.category=='criticalOmission' and item.sourceEvidence==source and item.generatedText=='' for item in validatePair(source,output))


def testRecognizedPlanParaphraseDoesNotProduceOmissionAlarm():
    assert not [item for item in validatePair('I plan to inspect the turbine.','I am planning to inspect the turbine.') if item.category=='criticalOmission']
