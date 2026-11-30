import pytest
from app.changeExplainer import paragraphChanges

@pytest.mark.parametrize('source,output',[
 ('The filter is pending. The pump is offline.','The filter is pending.\n\nThe pump is offline.'),
 ('é 🥁\r\n\r\nThe filter is pending. The pump is offline.','é 🥁\r\n\r\nThe filter is pending.\r\n\r\nThe pump is offline.'),
])
def testExactParagraphEvidence(source,output):
    changes=paragraphChanges(source,output)
    assert len(changes)==1
    assert source.count(changes[0].sourceEvidence)==1 and output.count(changes[0].generatedEvidence)==1
    assert changes[0].requiresHumanReview and 'may' in changes[0].whyHelpful

@pytest.mark.parametrize('source,output',[
 ('Original.','Original.'),
 ('The cost is estimated. The quote is pending.','The cost is definite.\n\nThe quote is pending.'),
 ('The ramp is required. The venue is ready.','The venue is ready.\n\nWelcome.'),
 ('One line.','One line.\n\nInvented line.'),
 ('Soft wrapped\ntext.','Soft\nwrapped text.'),
 ('First.\n\nSecond.','Second.\n\nFirst.'),
 ('A. B.\n\nA. B.','A.\n\nB.\n\nA.\n\nB.'),
])
def testLineCountsAndRewordingAreNotStructuralProof(source,output):
    assert paragraphChanges(source,output)==[]
