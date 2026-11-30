"""Numerical/timing checks are bounded evidence checks, not semantic proof."""
import json
from unittest.mock import patch
import pytest
from app.numericalTiming import recognizeNumericalTiming,reviewNumericalTiming
from app.composeAdaptation import ComposeRequest,ComposeValidationRequest,adaptResponse,validateAdaptedResponse
from app.meaningValidator import validateMeaning
from app.providers.ollamaProvider import OllamaProvider

targeted={'numericalChange','quantityChanged','deadlineChange','timingChanged'}


def checks(source,output):return [item for item in reviewNumericalTiming(source,output) if item.category in targeted]


@pytest.mark.parametrize('source,output',[
    ('Five employees joined.','5 employees joined.'),
    ('Forty participants joined.','40 participants joined.'),
    ('We received twenty-five applications.','We received 25 applications.'),
    ('We received one hundred and twenty-five applications.','We received 125 applications.'),
    ('We received two thousand four hundred applications.','We received 2,400 applications.'),
    ('The cost is $4,800.','The cost is $4800.'),
    ('The increase is 3.50%.','The increase is 3.5%.'),
    ('It takes 5 hrs.','It takes 5 hours.'),
    ('The mass is 5 kilograms.','The mass is 5 kg.'),
    ('The mass is 5kg.','The mass is 5 kg.'),
    ('Send the report at 3:00 PM.','Send the report at 3 PM.'),
    ('Send the report at 3 p.m.','Send the report at 15:00.'),
    ('Send the report at 12 AM.','Send the report at 00:00.'),
    ('Send the report at 12 PM.','Send the report at 12:00.'),
    ('Send the report on December 4, 2026.','Send the report on 4 December 2026.'),
    ('Send the report on December 4, 2026.','Send the report on 2026-12-04.'),
    ('1. Review the report.\n2. Confirm the quote.','Review the report.\nConfirm the quote.'),
    ('We support one another.','We support one team.'),
    ('Ask One Direction to perform.','Ask One Direction to perform.'),
])
def testEquivalentFormattingControls(source,output):
    assert not checks(source,output)


@pytest.mark.parametrize('source,output',[
    ('The return is -5%.','The return is 5%.'),
    ('The return is +5%.','The return is -5%.'),
    ('The cost is $4,800.','The cost is €4,800.'),
    ('The cost is USD 4800.','The cost is CAD 4800.'),
    ('The cost is $4800.','The cost is USD 4800.'),
    ('The balance is -$500.','The balance is $500.'),
    ('The increase is 5%.','The increase is 5 percentage points.'),
    ('It takes 5 hours.','It takes 5 minutes.'),
    ('The mass is 5 kg.','The mass is 5000 g.'),
    ('The mass is 5.0 kg.','The mass is 5 kg.'),
    ('The score is 3.50.','The score is 3.5.'),
    ('Version 4.0 is preliminary.','Version 4 is preliminary.'),
    ('Ticket ABC-123 is open.','Ticket ABC-124 is open.'),
    ('ABC-123 is open.','ABC-124 is open.'),
    ('Send it on Friday.','Send it by Friday.'),
    ('Send it Friday.','Send it this Friday.'),
    ('Send it after the meeting.','Send it immediately after the meeting.'),
    ('Send it at 3 PM UTC.','Send it at 3 PM EST.'),
    ('Send it at 3 PM UTC.','Send it at 3 PM.'),
    ('Send it at 3 PM America/New_York.','Send it at 3 PM America/Chicago.'),
    ('Send it on 04/05/2026.','Send it on 05/04/2026.'),
    ('Send it on December 4.','Send it on December 4, 2026.'),
])
def testMaterialDistinctionsRetainExactEvidence(source,output):
    findings=checks(source,output)
    assert findings
    assert any(item.sourceEvidence==source and item.generatedText==output for item in findings)


@pytest.mark.parametrize('source,output,category',[
    ('Northstar Events: $4,800. Summit Planning: $5,200.','Northstar Events: $5,200. Summit Planning: $4,800.','numericalChange'),
    ('I plan to send the report on Monday. I can share the quote on Friday.','I plan to send the report on Friday. I can share the quote on Monday.','timingChanged'),
    ('Send the report at 15:00. Share the quote at 16:00.','Send the report at 16:00. Share the quote at 15:00.','timingChanged'),
    ('Send the report on December 4. Share the quote on December 5.','Send the report on December 5. Share the quote on December 4.','deadlineChange'),
])
def testIndependentSwapsAreLocalized(source,output,category):
    findings=[item for item in checks(source,output) if item.category==category]
    assert len(findings)==2
    assert [(item.sourceEvidence,item.generatedText) for item in findings]==list(zip([p+'.' for p in source.rstrip('.').split('. ')],[p+'.' for p in output.rstrip('.').split('. ')]))


def testRepeatedQuantityLossHasExactNounEvidence():
    source='We received 2 reports and 2 summaries.';output='We received 2 reports and summaries.'
    findings=checks(source,output)
    assert any(item.sourceEvidence=='2 summaries' and not item.generatedText for item in findings)


def testRepeatedPassagesKeepOccurrenceRecords():
    sentence='We received 2 reports.'
    records=recognizeNumericalTiming('é\r\n'+sentence+'\r\n'+sentence)
    assert len(records)==2 and records[0].startOffset!=records[1].startOffset
    text='é\r\n'+sentence+'\r\n'+sentence
    assert all(text[item.startOffset:item.endOffset]==item.excerpt for item in records)


def testMultipleTimesWithinSamePassageStaySeparate():
    source='Send the report at 3 PM and share the quote at 4 PM.';output='Send the report at 4 PM and share the quote at 3 PM.'
    findings=checks(source,output)
    assert len([item for item in findings if item.category=='timingChanged'])==2
    final=validateAdaptedResponse(ComposeValidationRequest(originalDraft=source,improvedDraft=output)).findings
    assert len([item for item in final if item.category=='timingChanged'])==2


@pytest.mark.parametrize('source,output',[
    ('We received 2 reports. We sent 3 reports.','We received 3 reports. We sent 2 reports.'),
    ('Send the report at 3 PM, share the quote at 4 PM.','Send the report at 4 PM, share the quote at 3 PM.'),
    ('Work from 3 PM to 4 PM.','Work from 4 PM to 3 PM.'),
])
def testAdditionalAssociationsAreNotHiddenByEqualGlobalValues(source,output):
    assert len(checks(source,output))>=2


def testExplicitRestatementCanBeRemovedWithoutCountAlarm():
    assert not checks('Five employees joined. These five employees completed training.','Five employees joined and completed training.')


@pytest.mark.parametrize('noun',['applications','delegates','bicycles','invoices','widgets'])
def testQuantityRecognitionDoesNotRequireFixtureNounVocabulary(noun):
    source=f'We received twenty-five {noun}.';output=f'We received 26 {noun}.'
    assert checks(source,output)
    records=recognizeNumericalTiming(source)
    assert len(records)==1 and records[0].value=='25' and records[0].subject


def testInternalRepresentationPreservesExplicitEvidenceAndPrecision():
    text='é\r\nNorthstar Events: USD 4,800.00. Send the report by next Friday at 15:00 UTC.'
    records=recognizeNumericalTiming(text)
    assert all(text[item.startOffset:item.endOffset]==item.excerpt and text[item.passageStart:item.passageEnd]==item.passage for item in records)
    amount=records[0]
    assert (amount.value,amount.currency,amount.precision,amount.subject)==('4800','USD',2,'northstar event')
    assert any(item.value=='by:next friday' for item in records)


def testNumberWordsInNamesAndIdiomsAreNotAutomaticQuantities():
    assert not recognizeNumericalTiming('We support one another. On the one hand, ask One Direction. We work as one team.')


def testParenthesizedListMarkersAreNotQuantities():
    assert not checks('(1) Review the report.\n(2) Check the quote.','Review the report.\nCheck the quote.')


def testPublicValidationContractIsUnchanged():
    validation=validateAdaptedResponse(ComposeValidationRequest(originalDraft='Five employees joined.',improvedDraft='Six employees joined.'))
    assert all(set(item.model_dump())=={'category','severity','explanation','sourceEvidence','generatedText','suggestedAction','reviewMethod'} for item in validation.findings)
    assert validation.semanticStatus=='unavailable' and validation.status=='reviewRequired'


def testAmbiguousDateNeverUsesLocaleOrCurrentDate():
    records=recognizeNumericalTiming('Send it on 04/05/2026 and this Friday.')
    assert records[0].ambiguous
    assert records[1].value=='this friday'
    assert not checks('Send it on 04/05/2026.','Send it on 04/05/2026.')


def testAmbiguousUnitAbbreviationDoesNotAuthorizeAConversion():
    assert recognizeNumericalTiming('The distance is 5 m.')[0].ambiguous
    findings=checks('The distance is 5 m.','The distance is 5 meters.')
    assert findings and all('ambiguous' in item.explanation for item in findings)
    assert not checks('The distance is 5 m.','The distance is 5 m.')


def testUnresolvedRepeatedAssociationsRemainReviewable():
    source='Receive 2 reports in the first batch. Receive 3 reports in the second batch.'
    output='Receive 3 reports in the first batch. Receive 2 reports in the second batch.'
    findings=checks(source,output)
    assert len(findings)==2 and all('ambiguous' in item.explanation for item in findings)


def testConfirmedValuesStayInTheirOwnFields():
    result=validateMeaning('Please send the report.','Please send the report on December 4, 2026. Retain 15%.')
    assert any(item.category=='numericalChange' for item in result.findings)
    # Bare answer values may be placed into a sentence, but cannot authorize
    # unrelated source changes or a new currency/unit.
    assert not reviewNumericalTiming('','Send it by December 4, 2026. The rate is 15%.',['December 4, 2026','15%'])
    assert reviewNumericalTiming('The cost is $500.','The cost is €500.',['500'])
    assert reviewNumericalTiming('','The count is 153.',['15','3'])


def testInitialAdaptationAndEditedRevalidationShareNumericalChecks():
    source='We received twenty-five applications. Send the report on Monday.'
    output='We received 26 applications. Send the report on Friday.'
    provider=OllamaProvider('http://127.0.0.1:11434','qwen3.5:4b')
    with patch.object(provider,'chat',return_value=json.dumps({'adaptedDraft':output,'styleAdjustments':[]})) as call:
        result=adaptResponse(ComposeRequest(originalDraft=source,targetStyle='Analytical',audience={'group':'Reader'}),provider)
    validation=validateAdaptedResponse(ComposeValidationRequest(originalDraft=source,improvedDraft=output))
    assert [f.model_dump() for f in result.validation.findings]==[f.model_dump() for f in validation.findings]
    assert call.call_count==1 and validation.status=='reviewRequired' and validation.semanticStatus=='unavailable'
    edited=validateAdaptedResponse(ComposeValidationRequest(originalDraft=source,improvedDraft=source))
    assert not edited.findings and edited.status=='reviewRequired'
