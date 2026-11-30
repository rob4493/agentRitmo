"""Unfamiliar synthetic controls; not a reconstruction of a missing live pair."""
import pytest
from regressionAssertions import validatePair

@pytest.mark.parametrize('number',['one','two','six'])
@pytest.mark.parametrize('separator',['-','‐','‑'])
def testAttributiveDurations(number,separator):
    findings=validatePair(f'Implementation takes {number} weeks.',f'Implementation takes a {number}{separator}week period.')
    assert not [f for f in findings if f.category in {'numericalChange','quantityChanged'}]

@pytest.mark.parametrize('source,output,category',[
 ('ProjectHub costs $480. TaskFlow costs $520.','TaskFlow costs $480. ProjectHub costs $520.','numericalChange'),
 ('Birch costs an estimated $640.','Birch costs $640.','decisionStatusChanged'),
 ('Birch implementation is expected to take two weeks.','Birch implementation takes two weeks.','decisionStatusChanged'),
 ('Implementation takes two weeks.','Implementation takes a three-week period.','quantityChanged'),
 ('Implementation takes two weeks.','Implementation takes two days.','quantityChanged'),
 ('Hi Alex,\n\nThanks,\nMorgan','Hi Alex,\n\nThanks,\nJamie','senderIdentityChanged'),
])
def testMaterialPositiveControls(source,output,category):
    assert any(f.category==category for f in validatePair(source,output))

@pytest.mark.parametrize('a,b',[('ProjectHub','TaskFlow'),('Birch','Cedar')])
def testReorganizedSuppliers(a,b):
    source=f'{a} has an estimated cost of $480 and implementation takes two weeks. {b} costs $520 and implementation takes one week.'
    output=f'{b} costs $520. Implementation takes a one-week period.\n\n{a} has an estimated cost of $480. Implementation takes a two-week period.'
    findings=validatePair(source,output)
    assert not [f for f in findings if 'explicitly named subject differs' in f.explanation]
    assert not [f for f in findings if f.category=='decisionStatusChanged' and a in f.sourceEvidence and b in f.generatedText]
