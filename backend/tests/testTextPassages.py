import pytest
from app.textPassages import splitPassages

@pytest.mark.parametrize('text,expected',[
 ('I can send it at 3 p.m. on Friday if needed.',['I can send it at 3 p.m. on Friday if needed.']),
 ('The cost is approx. $4,800.',['The cost is approx. $4,800.']),
 ('Please ask Dr. Lee to approve it.',['Please ask Dr. Lee to approve it.']),
 ('1. Review the report\n2. Confirm the budget',['1. Review the report','2. Confirm the budget']),
 ('The cost is $4,800. The version is 2.4.1.',['The cost is $4,800.','The version is 2.4.1.']),
 ('The meeting starts at 3 p.m. Please arrive early.',['The meeting starts at 3 p.m.','Please arrive early.']),
 ('Ask Mr. Chen, Mrs. Lee and Prof. Singh.',['Ask Mr. Chen, Mrs. Lee and Prof. Singh.']),
 ('Use examples, e.g. reports and charts, i.e. supporting material.',['Use examples, e.g. reports and charts, i.e. supporting material.']),
 ('Bring reports, etc. Please label them.',['Bring reports, etc.','Please label them.']),
 ('At 9 a.m. we begin. At 5 p.m. We stop.',['At 9 a.m. we begin.','At 5 p.m.','We stop.']),
 ('• Review the report\r\n- Confirm the budget\r\n3) Send the result',['• Review the report','- Confirm the budget','3) Send the result']),
 ('“Please check.” Then reply.',['“Please check.”','Then reply.']),
 ('He wrote, "Ready?" We replied.',['He wrote, "Ready?"','We replied.']),
 ('First sentence! Another? Last.',['First sentence!','Another?','Last.']),
 ('Ready！ Proceed。 Done？',['Ready！','Proceed。','Done？']),
 ('A paragraph wraps\nonto another line. Next sentence.',['A paragraph wraps\nonto another line.','Next sentence.']),
 ('Hi Taylor,\r\n\r\nPlease review.\r\nThanks,\r\nMorgan',['Hi Taylor,','Please review.','Thanks,','Morgan']),
 ('  Repeated. Repeated.  ',['Repeated.','Repeated.']),
 ('First paragraph\n\nSecond paragraph',['First paragraph','Second paragraph']),
 ('',[]),(' \t\r\n ',[]),
])
def testPassageBoundaries(text,expected):
    from app.textPassages import splitPassagesWithOffsets
    assert splitPassages(text)==expected
    assert all(text[item.startOffset:item.endOffset]==item.passageText for item in splitPassagesWithOffsets(text))


def testExactOffsetsAndRepeatedPositions():
    from app.textPassages import splitPassagesWithOffsets
    text='  😀 “Again.”\r\n\r\nAgain. Again.\nA wrapped\r\nparagraph.  '
    passages=splitPassagesWithOffsets(text)
    assert [item.passageText for item in passages]==splitPassages(text)
    assert all(text[item.startOffset:item.endOffset]==item.passageText for item in passages)
    assert all(left.endOffset<=right.startOffset for left,right in zip(passages,passages[1:]))
    repeats=[item for item in passages if item.passageText=='Again.']
    assert len(repeats)==2 and repeats[0].startOffset!=repeats[1].startOffset
    assert passages[0].startOffset==2  # Python characters, not UTF-8 bytes or UTF-16 units.


def testEveryNonWhitespaceCharacterIsRetained():
    from app.textPassages import splitPassagesWithOffsets
    text='Subject: Update\r\nHi Lee,\n\n1. Ask Dr. Smith at 3 p.m.\n2. Check v2.4.1 ($4,800.50).\n\nThanks,\n😀'
    passages=splitPassagesWithOffsets(text)
    covered={position for item in passages for position in range(item.startOffset,item.endOffset)}
    assert all(char.isspace() or index in covered for index,char in enumerate(text))

@pytest.mark.parametrize('text,expected',[
 ('1. Review the report\n   before sending it\n2. Confirm the budget',['1. Review the report\n   before sending it','2. Confirm the budget']),
 ('Bring reports, etc. Budget details follow.',['Bring reports, etc.','Budget details follow.']),
 ('Please ask Dr. Lee. We can wait.',['Please ask Dr. Lee.','We can wait.']),
 ('Well… maybe later. Next step.',['Well… maybe later.','Next step.']),
 ('“Ready?” she asked. We agreed.',['“Ready?” she asked.','We agreed.']),
 ('Version 2.4.1 costs $4,800.50. Confirm it.',['Version 2.4.1 costs $4,800.50.','Confirm it.']),
 ('Use i.e. clear wording. Please reply.',['Use i.e. clear wording.','Please reply.']),
])
def testAdditionalContexts(text,expected):
    from app.textPassages import splitPassagesWithOffsets
    passages=splitPassagesWithOffsets(text)
    assert [item.passageText for item in passages]==expected
    assert all(text[item.startOffset:item.endOffset]==item.passageText for item in passages)


@pytest.mark.parametrize('text,expected',[
 ('We stop at 3 p.m. Lunch follows.',['We stop at 3 p.m.','Lunch follows.']),
 ('We stop at 3 p.m. Friday if needed.',['We stop at 3 p.m. Friday if needed.']),
 ('We stop at 3 p.m. EST on Friday.',['We stop at 3 p.m. EST on Friday.']),
])
def testClockBoundaryContext(text,expected):
    assert splitPassages(text)==expected

def testCorrectedBoundaryKeepsFullFactAndClarificationEvidence():
    from app.factExtractor import extractFacts
    from app.ambiguityChecker import findAmbiguities
    text='Please ask Dr. Lee to send it by EOD.'
    assert [item.sourcePassage for item in extractFacts(text).facts]==[text]
    assert [item.sourcePassage for item in findAmbiguities(text)]==[text]


def testClarificationForOldFragmentCannotAuthorizeNewPassage():
    from hashlib import sha256
    from app.ambiguityChecker import unresolvedQuestions
    from app.emailSchemas import Clarification
    oldPassage='Lee to send it by EOD.'
    oldId='ambiguity'+sha256(f'deadline:{oldPassage}'.encode()).hexdigest()[:16]
    answer=Clarification(ambiguityId=oldId,sourcePassage=oldPassage,answer='Friday at 3 PM UTC')
    with pytest.raises(ValueError,match='no longer matches'):
        unresolvedQuestions('Please ask Dr. Lee to send it by EOD.',[answer])

@pytest.mark.parametrize('text,expected',[
 ('1.1. Review the report\n1.2. Confirm the budget',['1.1. Review the report','1.2. Confirm the budget']),
 ('(1) Review the report\n(2) Confirm the budget',['(1) Review the report','(2) Confirm the budget']),
])
def testNestedAndParenthesizedListMarkers(text,expected):
    assert splitPassages(text)==expected
