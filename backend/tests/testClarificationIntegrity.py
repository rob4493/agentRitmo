"""Bounded ambiguity and workflow integrity; no live inference."""
from copy import deepcopy
import json
from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.ambiguityChecker import findAmbiguities,unresolvedQuestions
from app.emailSchemas import AudienceContext,Clarification
from app.providers.ollamaProvider import OllamaProvider


@pytest.mark.parametrize('text',[
 'Please send the report by EOD.',
 'Please send the report by EOD, after our 10:30 meeting.',
 'The meeting is at 3 PM, but please send the report by EOD.',
 'Please send the report by EOD (our meeting is at 17:00 UTC on November 20, 2026).',
 'Please send the report by EOD (17:00).',
 'Please send the report by EOD (17:00 on November 20, 2026).',
])
def testDeadlineRequiresAnAssociatedDefinition(text):
    questions=[q for q in findAmbiguities(text) if q.category=='deadline']
    assert len(questions)==1 and questions[0].sourcePassage==text


@pytest.mark.parametrize('text',[
 'Please send the report before EOD (17:00 America/New_York on November 20, 2026).',
 'Please send the report by EOD (5 PM UTC on November 20, 2026).',
 'Please send the report by Friday.',
 'I can share the quote next week.',
 'I will share the update after the meeting.',
])
def testDefinedDeadlinesAndOrdinaryTimingArePreserved(text):
    assert not findAmbiguities(text)


def testQuestionRequestsOnlyMissingDeadlineDetails():
    question=findAmbiguities('Send the report by EOD (17:00 UTC).')[0]
    assert 'date' in question.question and 'time zone' not in question.question


def testConditionalPermissionDoesNotBecomeApprovalRequirement():
    assert not findAmbiguities('We can proceed unless anyone objects.')
    question=findAmbiguities('We will proceed unless anyone objects.')[0]
    assert question.category=='approval' and question.question=='Can you proceed if no objections are received, or is explicit approval required?'


@pytest.mark.parametrize('text',[
 'Please approve the budget.','Could you choose the venue?',
 'Select the supplier.','Let us know which option to use.',
 'We need your decision on the proposal.',
])
def testActualDecisionRequests(text):
    assert not findAmbiguities(text,AudienceContext(group='Team',communicationObjectives='Request a decision'))


@pytest.mark.parametrize('text',[
 'We decided to approve the budget.','Do not approve the budget.',
 'The budget approval is pending.','We recommend approving the budget.',
 'We have authorization to proceed.','We will approve the budget.',
])
def testDecisionVocabularyIsNotARequest(text):
    assert findAmbiguities(text,AudienceContext(group='Team',communicationObjectives='Request a decision'))
    assert not findAmbiguities(text)


def testUnclearDecisionSubjectGetsFocusedQuestion():
    assert findAmbiguities('Please approve it.',AudienceContext(group='Team',communicationObjectives='Request a decision'))[0].question=='Which item or proposal are you asking the reader to decide on?'


def testActionAndDecisionQuestionsDoNotDuplicateTheSameIssue():
    audience=AudienceContext(group='Team',communicationObjectives='Request a decision')
    questions=findAmbiguities('Please circle back by EOD.',audience)
    assert [q.category for q in questions]==['requestedAction','deadline']
    assert 'decision' in questions[0].question
    assert 'Which item' in findAmbiguities('Please decide on this.',audience)[0].question


@pytest.mark.parametrize('text',[
 'The estimated cost is $4,800.','The results are preliminary.',
 'Approval is pending.','The arrangements are proposed.',
 'I plan to send an update.','I can send the quote if needed.',
 'The date is unconfirmed.','We approved the budget.',
])
def testLegitimateUncertaintyIsNotForcedToCertainty(text):
    assert not findAmbiguities(text)


def testStableIdsBindWholeRevisionAndOccurrences():
    sentence='Please send the report by EOD.'
    text='Finance:\n'+sentence+'\n\nHR:\n'+sentence
    first=findAmbiguities(text);assert first==findAmbiguities(text)
    assert len(first)==2 and first[0].ambiguityId!=first[1].ambiguityId
    assert all(q.sourcePassage==sentence and len(q.ambiguityId)<=80 for q in first)
    answers=[Clarification(ambiguityId=q.ambiguityId,sourcePassage=q.sourcePassage,answer='Friday at 3 PM UTC') for q in first]
    assert not unresolvedQuestions(text,answers)
    with pytest.raises(ValueError,match='no longer matches'):unresolvedQuestions(text.replace('Finance','Accounting'),answers)


def testIndependentTriggersWithinOnePassageStayIndependent():
    questions=findAmbiguities('Please send the report by EOD, and please send the quote by EOD.')
    assert len(questions)==2 and questions[0].sourcePassage==questions[1].sourcePassage
    assert questions[0].ambiguityId!=questions[1].ambiguityId


def testDuplicateCrossQuestionAndLegacyAnswersAreRejected():
    source='Please circle back by EOD.';questions=findAmbiguities(source)
    answer=Clarification(ambiguityId=questions[0].ambiguityId,sourcePassage=source,answer='Discuss the proposal.')
    with pytest.raises(ValueError,match='one answer'):unresolvedQuestions(source,[answer,answer])
    with pytest.raises(ValueError,match='no longer matches'):unresolvedQuestions(source,[answer.model_copy(update={'sourcePassage':'Another passage.'})])
    with pytest.raises(ValueError,match='no longer matches'):unresolvedQuestions(source,[answer.model_copy(update={'ambiguityId':'ambiguityLegacy'})])
    assert len(unresolvedQuestions(source,[answer]))==1


def testRelevantAudienceObjectiveBindsAnswersButCosmeticFieldsDoNot():
    source='Please send the report by EOD.'
    audience=AudienceContext(group='Team',communicationObjectives='Request a decision about budget')
    questions=findAmbiguities(source,audience)
    assert questions==findAmbiguities(source,audience.model_copy(update={'group':'Another reader','preferences':'Short sentences'}))
    answer=Clarification(ambiguityId=questions[0].ambiguityId,sourcePassage=questions[0].sourcePassage,answer='Friday at 3 PM UTC')
    with pytest.raises(ValueError,match='no longer matches'):unresolvedQuestions(source,[answer],audience.model_copy(update={'communicationObjectives':'Request a decision about venue'}))


@pytest.mark.parametrize('endpoint',['improve','adaptResponse'])
def testGenerationWorkflowClarificationIntegrity(endpoint,monkeypatch):
    monkeypatch.setenv('COMMUNICATION_PROVIDER','ollama' if endpoint=='adaptResponse' else 'mock')
    client=TestClient(app)
    body={'originalDraft':'Please send the report by EOD.','audience':{'group':'Reader'}}
    if endpoint=='adaptResponse':body.update(targetStyle='Driver',receivedEmail='The deadline is Friday at 3 PM UTC.')
    frozen=deepcopy(body)
    analysis=client.post('/api/analyze',json=body).json();question=analysis['ambiguities'][0]
    assert analysis['confirmedContext']==[]
    with patch.object(OllamaProvider,'chat') as chat,patch('app.providers.mockProvider.MockProvider.improve') as improve:
        response=client.post('/api/'+endpoint,json=body)
        assert response.status_code==409 and response.json()['detail']['questions']==analysis['ambiguities']
        chat.assert_not_called();improve.assert_not_called()
    body['clarifications']=[{'ambiguityId':question['ambiguityId'],'sourcePassage':question['sourcePassage'],'answer':'Friday at 3 PM UTC'}]
    analysis=client.post('/api/analyze',json=body).json()
    assert analysis['ambiguities']==[]
    fact=analysis['confirmedContext'][0]
    assert fact['origin']=='userConfirmedContext' and fact['evidenceSource']=='clarification' and fact['factId']==question['ambiguityId']
    output='Please send the report Friday at 3 PM UTC.'
    with patch.object(OllamaProvider,'chat',return_value=json.dumps({'adaptedDraft':output,'styleAdjustments':[]})) as chat,patch('app.providers.mockProvider.MockProvider.improve',return_value=output) as improve:
        response=client.post('/api/'+endpoint,json=body)
        assert response.status_code==200
        assert (chat.call_count,improve.call_count)==((1,0) if endpoint=='adaptResponse' else (0,1))
    assert frozen['originalDraft']==body['originalDraft']
    stale={**body,'originalDraft':body['originalDraft']+' The report is for HR.'}
    with patch.object(OllamaProvider,'chat') as chat,patch('app.providers.mockProvider.MockProvider.improve') as improve:
        assert client.post('/api/'+endpoint,json=stale).status_code==422
        chat.assert_not_called();improve.assert_not_called()
    assert client.post('/api/analyze',json=stale).status_code==422
    fresh=client.post('/api/analyze',json={**stale,'clarifications':[]}).json()['ambiguities'][0]
    assert fresh['ambiguityId']!=question['ambiguityId']
    duplicate={**body,'clarifications':body['clarifications']*2}
    assert client.post('/api/'+endpoint,json=duplicate).status_code==422
    validateEndpoint='adaptResponse/validate' if endpoint=='adaptResponse' else 'validate'
    validation={key:value for key,value in stale.items() if key!='targetStyle'}
    validation.update(improvedDraft=output)
    assert client.post('/api/'+validateEndpoint,json=validation).status_code==422
