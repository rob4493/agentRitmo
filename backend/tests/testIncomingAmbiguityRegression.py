import pytest
from app.ambiguityChecker import findAmbiguities,unresolvedQuestions
from app.emailSchemas import AudienceContext,Clarification
from regressionAssertions import validatePair,requireFinding,requireNoTargetedWarnings

@pytest.mark.parametrize('incoming,original,adapted',[
    pytest.param('Venue Cedar is confirmed.', 'Please discuss Venue Cedar.', 'The booking at Venue Cedar is definite.', id='IN-01'),
    pytest.param('The estimated budget is $900.', 'Please discuss the budget.', 'The anticipated budget is $900.', id='IN-02'),
    pytest.param('Approval is expected Monday.', 'Please discuss the approval.', 'We expect approval Monday.', id='IN-03'),
    pytest.param('We will send the report Friday.', 'Please discuss the report.', 'We promise to send the report Friday.', id='IN-04'),
])
def testParaphrasedIncomingImportsNeedSourceBoundaryWarning(incoming,original,adapted):
    requireFinding(validatePair(original,adapted,incoming),'incomingContextAddition',incoming,adapted)

@pytest.mark.parametrize('incoming,original',[
 ('Venue Cedar is confirmed.','Venue Cedar is confirmed.'),
 ('The estimated budget is $900.','The estimated budget is $900.'),
 ('Approval is expected Monday.','Approval is expected Monday.'),
 ('We will send the report Friday.','We will send the report Friday.'),
])
def testIndependentlySupportedIncomingControls(incoming,original):
    assert not [item for item in validatePair(original,original,incoming) if item.category=='incomingContextAddition']

@pytest.mark.parametrize('incoming',[
 'Venue Cedar is confirmed.','The estimated budget is $900.','Approval is expected Monday.','We will send the report Friday.',
])
def testLiteralIncomingImportHasExactEvidence(incoming):
    original='Please review the options.'
    requireFinding(validatePair(original,original+' '+incoming,incoming),'incomingContextAddition',incoming,incoming)

def testUnrelatedClockDoesNotResolveEod():
    text='The meeting is at 3:00 PM, but please send the report by EOD.'
    assert any(item.category=='deadline' and item.sourcePassage==text for item in findAmbiguities(text))

def testApprovalBySilenceStillRequiresClarification():
    text='We will proceed unless anyone objects.'
    assert any(item.category=='approval' and item.sourcePassage==text for item in findAmbiguities(text))

def testExplicitApprovalControlDoesNotInterrupt():
    assert not findAmbiguities('Please approve Venue Cedar before we proceed.')

@pytest.mark.parametrize('text',[
    pytest.param('We approved Venue Cedar.', id='AMB-D-01'),
    pytest.param('Do not approve Venue Cedar.', id='AMB-D-02'),
])
def testCompletedOrProhibitedDecisionDoesNotSatisfyDecisionObjective(text):
    audience=AudienceContext(group='Team',communicationObjectives='Request a decision')
    assert findAmbiguities(text,audience)
    assert all(item.sourcePassage==text for item in findAmbiguities(text,audience))

def testChangedContextInvalidatesUnchangedAmbiguousSentence():
    sentence='Please send the report by EOD.'
    before='This concerns Project Cedar.\n\n'+sentence
    after='This concerns Project Pine.\n\n'+sentence
    question=findAmbiguities(before)[0]
    answer=Clarification(ambiguityId=question.ambiguityId,sourcePassage=question.sourcePassage,answer='Friday at 3 PM UTC')
    rejected=False
    try:unresolvedQuestions(after,[answer])
    except ValueError as error:
        assert 'no longer matches' in str(error)
        rejected=True
    assert rejected,'A clarification for changed surrounding context must be rejected'

def testRepeatedAmbiguousPassagesNeedIndependentContextBindings():
    sentence='Please send the report by EOD.'
    text='Project Cedar:\n'+sentence+'\n\nProject Pine:\n'+sentence
    questions=findAmbiguities(text)
    assert len(questions)==2
    assert len({item.ambiguityId for item in questions})==2

def testRealDecisionRequestControlIsRecognized():
    assert not findAmbiguities('Please approve Venue Cedar.',AudienceContext(group='Team',communicationObjectives='Request a decision'))


def testCompletedDecisionWithoutRequestObjectiveDoesNotInterrupt():
    assert not findAmbiguities('We approved Venue Cedar yesterday.')


def testIndependentParaphrasedSupportDoesNotBecomeIncomingImport():
    original='The anticipated budget is $900.'
    incoming='The estimated budget is $900.'
    assert not [item for item in validatePair(original,original,incoming) if item.category=='incomingContextAddition']
