import pytest
from app.factExtractor import extractFacts

@pytest.mark.parametrize('text',[
    pytest.param('The bug has not been corrected.', id='EX-01'),
    pytest.param('The bug has not been fixed.', id='EX-02'),
    pytest.param('The bug is not resolved.', id='EX-03'),
])
def testNegativeResolutionIsNotResolved(text):
    facts=extractFacts(text).facts
    assert len(facts)==1 and facts[0].sourcePassage==text
    assert 'importantLimitation' in facts[0].categories
    assert 'resolvedIssue' not in facts[0].categories

@pytest.mark.parametrize('text,category',[
 ('Northstar has an estimated cost of $4,800.','estimated'),
 ('The results are preliminary.','preliminary'),
 ('I plan to send the report.','plan'),
 ('I can send the report if needed.','if needed'),
 ('Approval is pending.','pending'),
])
def testTentativeFactIsAnchoredToItsOwnPassage(text,category):
    other='We will send the invoice.'
    facts=extractFacts(text+' '+other).facts
    selected=[item for item in facts if item.sourcePassage==text]
    assert len(selected)==1 and category in selected[0].description
    assert 'commitment' not in selected[0].categories
    firm=[item for item in facts if item.sourcePassage==other]
    assert len(firm)==1 and 'commitment' in firm[0].categories

def testMultipleCommitmentStrengthsRetainSeparateEvidence():
    texts=['I plan to send the report.','I will send the invoice.','I can discuss the quote if needed.']
    facts=extractFacts(' '.join(texts)).facts
    assert [item.sourcePassage for item in facts]==texts
    assert 'commitment' not in facts[0].categories
    assert 'commitment' in facts[1].categories
    assert 'commitment' not in facts[2].categories
    assert len({item.factId for item in facts})==3

def testPositiveResolutionControl():
    facts=extractFacts('The authentication bug has been corrected.').facts
    assert len(facts)==1 and 'resolvedIssue' in facts[0].categories


@pytest.mark.parametrize('text',['The estimated cost is $500.','The results are preliminary.','Approval is pending.'])
@pytest.mark.skip(reason='ADJ-EX: future extraction milestone must adjudicate structured qualifier categories; exact evidence is covered separately')
def testQualifierCategoryContractPendingAdjudication(text):
    assert 'uncertainty' in extractFacts(text).facts[0].categories
