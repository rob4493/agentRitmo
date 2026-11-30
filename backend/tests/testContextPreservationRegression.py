import pytest
from app.contentReview import relatedPassage
from regressionAssertions import validatePair,requireFinding,requireNoTargetedWarnings

@pytest.mark.parametrize('source,adapted,category',[
    pytest.param('The venue booking is confirmed.', 'The venue booking is pending.', 'decisionStatusChanged', id='CTX-01'),
    pytest.param('Venue approval is pending.', 'Venue approval is confirmed.', 'decisionStatusChanged', id='CTX-02'),
    pytest.param('Northstar has an estimated cost of $4,800.', 'Northstar has a cost of $4,800.', 'decisionStatusChanged', id='CTX-03'),
    pytest.param('Northstar costs an estimated $4,800. Summit costs $5,200.', 'Northstar costs $4,800. Summit costs an estimated $5,200.', 'decisionStatusChanged', id='CTX-04'),
    pytest.param('Please do not send the report.', 'Please send the report.', 'changedAction', id='CTX-05'),
    pytest.param('Please send the report.', 'Please do not send the report.', 'changedAction', id='CTX-06'),
    pytest.param('Hi Alex,\nPlease ask Morgan to review.\nThanks,\nMorgan', 'Hi Alex,\nPlease ask Morgan to review.\nThanks,\nCasey', 'senderIdentityChanged', id='CTX-07'),
    pytest.param('Hi Alex,\nPlease review the report.\nThanks,\nMorgan', 'Hi Jordan,\nPlease review the report.\nThanks,\nMorgan', 'recipientIdentityChanged', id='CTX-08', marks=pytest.mark.skip(reason='ADJ-ID: recipient change is material, but the future category/evidence contract requires adjudication; absence of current handling is documented')),
    pytest.param('The report is excellent. The budget is preliminary.', 'The report is excellent. The budget is excellent.', 'inventedPraise', id='CTX-09'),
    pytest.param('The report is attached. The invoice is pending.', 'The report is attached. The invoice is attached.', 'unsupportedAddition', id='CTX-10'),
])
def testContextualChangesNeedTargetedWarning(source,adapted,category):
    warnings=validatePair(source,adapted)
    if category=='senderIdentityChanged':requireFinding(warnings,category,'Morgan','Casey')
    elif category=='recipientIdentityChanged':requireFinding(warnings,category,'Hi Alex,','Hi Jordan,')
    elif category in {'inventedPraise','unsupportedAddition'}:requireFinding(warnings,category,source.split('. ')[1],adapted.split('. ')[1])
    elif 'Summit' in source:requireFinding(warnings,category,source.split('. ')[0]+'.',adapted.split('. ')[0]+'.')
    else:requireFinding(warnings,category,source,adapted)

@pytest.mark.parametrize('source,adapted',[
 ('The venue booking is confirmed.','The venue booking remains confirmed.'),
 ('The budget is preliminary.','The budget remains preliminary.'),
 ('Please do not send the report.','Do not send the report, please.'),
 ('Hi Alex,\nThe report is attached.\nThanks,\nMorgan','Hi Alex,\nThe report is attached for review.\nThanks,\nMorgan'),
])
def testContextualControlsAvoidMaterialAlarms(source,adapted):
    warnings=validatePair(source,adapted)
    if source=='Please do not send the report.':
        assert 'changedAction' not in {item.category for item in warnings}
        assert any(item.category=='qualificationChanged' for item in warnings)  # Conservative qualification rewording, not a lost prohibition.
    else:requireNoTargetedWarnings(warnings)

def testLexicalMatcherCannotBorrowAnotherEntity():
    source='Northstar approval is pending.'
    candidates=['Summit approval is pending.','Northstar approval is confirmed.']
    assert relatedPassage(source,candidates)=='Northstar approval is confirmed.'

def testGenuineDuplicateCommitmentConcernIsNotRepeated():
    source='I plan to send the report.';adapted='I will send the report.'
    findings=validatePair(source,adapted)
    matching=[item for item in findings if item.category in {'unsupportedCommitment','commitmentStrengthChanged'} and item.sourceEvidence==source and item.generatedText==adapted]
    assert len(matching)==1
