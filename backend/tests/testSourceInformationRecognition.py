"""Milestone3 source cue recognition, not semantic-equivalence assertions."""
import pytest
from app.factExtractor import extractFacts,passageCategories

@pytest.mark.parametrize('text,kind,value,polarity',[
 ('The bug is resolved.','status','resolved','positive'),
 ('The bug has been corrected.','status','resolved','positive'),
 ('The bug has not been corrected.','status','resolved','negative'),
 ('The bug remains unresolved.','status','unresolved','positive'),
 ('The bug is not yet fixed.','status','resolved','negative'),
 ('The booking is confirmed.','status','confirmed','positive'),
 ('The booking is not confirmed.','status','confirmed','negative'),
 ('Approval is pending.','status','pending','positive'),
 ('Approval has been granted.','status','approved','positive'),
 ('The estimated cost is $500.','qualification','estimated','positive'),
 ('Approximately 40 employees joined.','qualification','approximate','positive'),
 ('The results are preliminary.','qualification','preliminary','positive'),
 ('The action is proposed.','qualification','proposed','positive'),
 ('The arrangement is tentative.','qualification','tentative','positive'),
 ('The information is unconfirmed.','qualification','unconfirmed','positive'),
 ('The date is unknown.','qualification','unknown','positive'),
 ('I plan to send the report.','action','plannedAction','positive'),
 ('I intend to send the report.','action','intention','positive'),
 ('I can send the report.','action','capability','positive'),
 ('I can send the report if needed.','action','conditionalOffer','uncertain'),
 ('I will send the report.','action','firmCommitment','positive'),
 ('I must send the report.','action','obligation','positive'),
 ('I have sent the report.','action','completedAction','positive'),
 ('Do not send the report.','action','prohibitedAction','negative'),
 ('Please send the report.','action','requestedAction','positive'),
])
def testSourceRecognition(text,kind,value,polarity):
    from app.factExtractor import recognizeSourceInformation
    matches=[item for item in recognizeSourceInformation(text) if item.kind==kind and item.value==value and item.polarity==polarity]
    assert matches
    assert all(text[item.startOffset:item.endOffset]==item.sourcePassage for item in matches)


def testMixedActionsStayClauseLocal():
    from app.factExtractor import recognizeSourceInformation
    text='I will review the report and I can send the quote if needed.'
    actions=[item for item in recognizeSourceInformation(text) if item.kind=='action']
    assert len(actions)==2
    assert actions[0].value=='firmCommitment' and actions[0].sourcePassage=='I will review the report'
    assert actions[1].value=='conditionalOffer' and actions[1].sourcePassage=='I can send the quote if needed.'
    assert 'if needed' not in actions[0].sourcePassage


def testNegativeStatementDoesNotNegateAnotherClause():
    from app.factExtractor import recognizeSourceInformation
    text='The invoice is not confirmed but the bug is fixed.'
    states=[item for item in recognizeSourceInformation(text) if item.kind=='status']
    assert [(item.value,item.polarity) for item in states]==[('confirmed','negative'),('resolved','positive')]
    assert 'resolvedIssue' in passageCategories(text)


def testMixedResolutionDoesNotClaimWholePassageResolved():
    from app.factExtractor import recognizeSourceInformation
    text='The export bug is fixed but the login bug is not resolved.'
    states=[item for item in recognizeSourceInformation(text) if item.kind=='status']
    assert [(item.value,item.polarity) for item in states]==[('resolved','positive'),('resolved','negative')]
    assert 'resolvedIssue' not in passageCategories(text)

@pytest.mark.parametrize('text',[
 'The bug may be fixed.','If the bug is fixed, we can continue.','It is unclear whether the bug is fixed.',
])
def testConditionalResolutionIsNotDefinite(text):
    assert 'resolvedIssue' not in passageCategories(text)


def testUnqualifiedAmountDoesNotBecomeConfirmed():
    from app.factExtractor import recognizeSourceInformation
    info=recognizeSourceInformation('The cost is $500.')
    assert not any(item.value in {'confirmed','estimated'} for item in info)


def testExactUnicodeOffsetsAndRepeatOccurrences():
    from app.factExtractor import recognizeSourceInformation
    text='😀\r\nThe booking is confirmed.\r\nThe booking is confirmed.'
    states=[item for item in recognizeSourceInformation(text) if item.kind=='status']
    assert len(states)==2 and states[0].startOffset!=states[1].startOffset
    assert all(text[item.startOffset:item.endOffset]==item.sourcePassage for item in states)


def testNoApprovalOrActionInferredFromAbsence():
    from app.factExtractor import recognizeSourceInformation
    assert not recognizeSourceInformation('Hello, team.')
    assert not any(item.value in {'approved','firmCommitment'} for item in recognizeSourceInformation('Approval status is unknown.'))


def testPublicEvidenceAndSchemaStayCompatible():
    from app.emailSchemas import AudienceContext
    from app.ambiguityChecker import findAmbiguities
    text='Please send the report by EOD.';question=findAmbiguities(text)[0]
    from app.emailSchemas import Clarification
    result=extractFacts(text,AudienceContext(group='Team',requiredDetails='Keep uncertainty.'),[Clarification(ambiguityId=question.ambiguityId,sourcePassage=question.sourcePassage,answer='Friday at 3 PM UTC')])
    assert result.facts[0].sourcePassage==text and result.facts[0].evidenceSource=='originalDraft'
    assert result.confirmedContext[0].evidenceSource=='clarification'
    assert result.confirmedContext[0].origin=='userConfirmedContext'
    assert result.confirmedContext[1].evidenceSource=='audienceContext'
    assert set(result.facts[0].model_dump())=={'factId','category','description','sourcePassage','critical','extractionUncertainty','categories','origin','evidenceSource'}


@pytest.mark.parametrize('text',[
 'The bug has never been corrected.',"The bug isn't fixed.",'The bug has not been fully corrected.',
])
def testAdditionalNegativeResolutionControls(text):
    assert 'resolvedIssue' not in passageCategories(text)


def testImprovementDoesNotBecomeResolution():
    from app.factExtractor import recognizeSourceInformation
    text='The issue has improved but is not resolved.'
    info=recognizeSourceInformation(text)
    assert any(item.value=='improved' and item.polarity=='positive' for item in info)
    assert any(item.value=='resolved' and item.polarity=='negative' for item in info)
    assert 'accomplishment' in passageCategories(text) and 'resolvedIssue' not in passageCategories(text)


def testNegatedCompletionIsNotAnAchievement():
    assert 'accomplishment' not in passageCategories('The report has not been completed.')
    assert 'accomplishment' in passageCategories('The report has been completed.')


def testMixedPositiveAndNegativeActionsAreNotGloballyNegated():
    from app.factExtractor import recognizeSourceInformation
    info=[item for item in recognizeSourceInformation('I will review the report and I must not send the quote.') if item.kind=='action']
    assert [(item.value,item.polarity) for item in info]==[('firmCommitment','positive'),('prohibitedAction','negative')]


def testPublicCompatibilityDoesNotIntroduceQualifierCategories():
    from app.meaningValidator import validateMeaning
    for text in ['The estimated cost is $500.','The results are preliminary.','I plan to send the report.']:
        result=extractFacts(text)
        assert result.facts[0].extractionUncertainty.startswith('Explicit source cues:')
        assert not validateMeaning(text,text).findings


@pytest.mark.parametrize('text',[
    "I haven't sent the report.","I have not sent the report.","I hadn't booked the venue.",
])
def testNegativeCompletedActionsRemainNegative(text):
    from app.factExtractor import recognizeSourceInformation
    actions=[item for item in recognizeSourceInformation(text) if item.kind=='action']
    assert len(actions)==1 and actions[0].value=='completedAction' and actions[0].polarity=='negative'


def testQuestionDoesNotAssertResolvedState():
    assert 'resolvedIssue' not in passageCategories('Is the bug fixed?')



def testAbsenceOfUnresolvedIssueDoesNotInventResolution():
    categories=passageCategories('No unresolved issues remain.')
    assert 'unresolvedIssue' not in categories and 'resolvedIssue' not in categories


def testLeadingConditionDoesNotBecomeFirmUnconditionalAction():
    from app.factExtractor import recognizeSourceInformation
    actions=[item for item in recognizeSourceInformation('If approved, I will review the report and I will send the quote.') if item.kind=='action']
    assert len(actions)==2 and all(item.polarity=='uncertain' for item in actions)



def testEmbeddedPassageOffsetsReferToOriginalDocument():
    from app.factExtractor import recognizeSourceInformation
    original='😀 Header\r\n\r\nThe estimated cost is $500.'
    fragment='The estimated cost is $500.';start=original.index(fragment)
    info=recognizeSourceInformation(fragment,start)
    assert info and all(original[item.startOffset:item.endOffset]==item.sourcePassage for item in info)


def testOneEstimateDoesNotConfirmOrAssignAnotherPrice():
    from app.factExtractor import recognizeSourceInformation
    text='Northstar costs an estimated $4,800 compared with $5,200 for Summit.'
    info=recognizeSourceInformation(text)
    assert any(item.kind=='qualification' and item.value=='estimated' for item in info)
    assert not any(item.value in {'confirmed','approved'} for item in info)
    assert all(set(item.__dict__)=={'kind','value','polarity','sourcePassage','startOffset','endOffset'} for item in info)


# Captured from the independently verified pre-Milestone3 fixtures.
fixtureFactIds={'atlas': ['factd9a94c875d7d', 'fact060a28db4806', 'fact0234ea3a6b65', 'fact0ddcb306d5a6', 'factd76b9a1b64e6', 'factc8f209861992', 'fact855e3cdcb12c', 'factcf7b7df700dc', 'fact42e7554f389b', 'fact62674faff4cd'], 'schedule': ['facta549bdd92376', 'fact060a28db4806', 'factc7168681d1fb', 'factb7d2520afa04', 'factd2dd52f8e95f', 'fact0adc738e5598', 'fact16675f497b20', 'factcec5f60bdffe', 'factcf52aa3b285b', 'fact62674faff4cd'], 'vendor': ['factf088291c768a', 'fact060a28db4806', 'fact2228e5f12d8e', 'factdd5bd97c62b5', 'fact03057e6f52f9', 'fact511163d4f8e6', 'fact90f8d7c58a08', 'facta70a9e007e58', 'fact71043438378c'], 'showcase': ['fact84e88cd9a0c5', 'fact060a28db4806', 'fact48e956f10bb9', 'factad70fd6de6c9', 'factbe9e6b7869ef', 'factac01774cd98b', 'facta998be9c2f06', 'fact0069877f2c9d', 'fact10d26a16c16b', 'factfc9c0202e9d0', 'factfde163b2d255']}

@pytest.mark.parametrize('caseId',list(fixtureFactIds))
def testApprovedFixtureIdentifiersRemainStable(caseId):
    import json
    from pathlib import Path
    cases=json.loads((Path(__file__).parent/'fixtures'/'composeFidelityCases.json').read_text(encoding='utf-8'))['cases']
    source=next(item['originalDraft'] for item in cases if item['id']==caseId)
    facts=extractFacts(source).facts
    assert [item.factId for item in facts]==fixtureFactIds[caseId]
    assert all(item.sourcePassage in source and item.evidenceSource=='originalDraft' and item.origin=='explicitSource' for item in facts)
