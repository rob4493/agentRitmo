import pytest
from regressionAssertions import validatePair,requireFinding,requireNoTargetedWarnings

@pytest.mark.parametrize('source,adapted,category',[
    pytest.param('I can provide an update afterward if needed.', 'I can follow up with you afterward if anything needs attention.', 'conditionChanged', id='COND-01'),
    pytest.param('I can send the report if you approve.', 'I can send the report unless you approve.', 'conditionChanged', id='COND-02'),
    pytest.param("I can send the file if you'd like.", 'I can send the file if you approve.', 'conditionChanged', id='COND-03'),
    pytest.param('I can send the report if needed.', 'I can send the report.', 'conditionChanged', id='COND-04'),
    pytest.param('I plan to send the report.', 'I will send the report.', 'unsupportedCommitment', id='COND-05'),
    pytest.param('I will send the report.', 'I plan to send the report.', 'commitmentStrengthChanged', id='COND-06'),
    pytest.param('I can send the report.', 'I will send the report.', 'unsupportedCommitment', id='COND-07'),
    pytest.param('I will send the report and I can bring the draft.', 'I will send the report and I will bring the draft.', 'commitmentStrengthChanged', id='COND-08'),
])
def testConditionAndCommitmentPassageAttribution(source,adapted,category):
    requireFinding(validatePair(source,adapted),category,source,adapted)

@pytest.mark.parametrize('source,adapted',[
    pytest.param('I plan to send the report.', 'I am planning to send the report.', id='COND-C-01'),
    pytest.param('I can send the report if needed.', 'If needed, I can send the report.', id='COND-C-02'),
    pytest.param('I will send the report.', 'The report will be sent.', id='COND-C-03'),
])
def testMeaningPreservingCommitmentControls(source,adapted):
    requireNoTargetedWarnings(validatePair(source,adapted))

def testTwoIndependentRemovedConditionsAreBothLocated():
    first='I can send the report if needed.';second='I can discuss the budget if requested.'
    outputFirst='I can send the report.';outputSecond='I can discuss the budget.'
    warnings=validatePair(first+' '+second,outputFirst+' '+outputSecond)
    requireFinding(warnings,'conditionChanged',first,outputFirst)
    requireFinding(warnings,'conditionChanged',second,outputSecond)

def testUnrelatedQualificationDoesNotMaskRemovedCondition():
    source='The status is not final. I can send the report if needed.'
    adapted='The status remains preliminary. I can send the report.'
    warnings=validatePair(source,adapted)
    requireFinding(warnings,'qualificationChanged','The status is not final.')
    requireFinding(warnings,'conditionChanged','I can send the report if needed.','I can send the report.')

def testIndependentNewCommitmentInRephrasedSentence():
    source='I plan to send the report.';adapted='I plan to send the report; I will also bring the draft.'
    requireFinding(validatePair(source,adapted),'unsupportedCommitment',source,adapted)

def testDistinctSeverityFindingsAreNotCollapsed():
    source='Please review the export issue. Please review the login issue.'
    adapted='Please review the critical export issue. Please review the urgent login issue.'
    warnings=validatePair(source,adapted)
    requireFinding(warnings,'addedSeverity',adapted='Please review the critical export issue.')
    requireFinding(warnings,'addedSeverity',adapted='Please review the urgent login issue.')


def testTwoIndependentCommitmentWarningsHaveOwnEvidence():
    first='I plan to send the report.';second='I plan to bring the draft.'
    outFirst='I will send the report.';outSecond='I will bring the draft.'
    warnings=validatePair(first+' '+second,outFirst+' '+outSecond)
    requireFinding(warnings,'unsupportedCommitment',first,outFirst)
    requireFinding(warnings,'unsupportedCommitment',second,outSecond)
    matching=[item for item in warnings if item.category=='unsupportedCommitment']
    assert len(matching)==2
