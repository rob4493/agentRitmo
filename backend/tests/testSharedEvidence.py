"""Shared association controls; exact evidence is not semantic verification."""
import pytest
from app.contextualEvidence import contextualClauses,matchContextEvidence,matchContextEvidences,evidenceEntities
from app.numericalTiming import reviewNumericalTiming
from regressionAssertions import validatePair

@pytest.mark.parametrize('source,output',[
 ('Cedar costs $50. Pine costs $60.','Pine costs $60. Cedar costs $50.'),
 ('Cedar costs $50 and Pine costs $60.','Pine costs $60. Cedar costs $50.'),
 ('Cedar costs $50. Pine costs $60.','Pine costs $60 and Cedar costs $50.'),
 ('Cedar costs $50. Delivery takes two weeks.','Cedar: $50; two-week delivery.'),
 ('Cedar costs $50. Delivery takes two weeks. Pine costs $60. Delivery takes one week.','• Pine: $60; 1-week delivery.\n• Cedar: $50; 2-week delivery.'),
 ('Cedar costs $50. Pine costs $50.','• Pine: $50.\n• Cedar: $50.'),
])
def testSharedNumericalAssociations(source,output):
    assert not reviewNumericalTiming(source,output)

@pytest.mark.parametrize('source,output',[
 ('Cedar costs $50. Pine costs $60.','Pine costs $50. Cedar costs $60.'),
 ('Cedar costs $50 and Pine costs $60.','Pine costs $50 and Cedar costs $60.'),
 ('Cedar delivery takes two weeks. Pine delivery takes one week.','• Pine: two-week delivery.\n• Cedar: one-week delivery.'),
])
def testSwapsRemainMaterialAndEntityBound(source,output):
    findings=reviewNumericalTiming(source,output)
    assert len(findings)>=2
    assert all('ambiguous' not in f.explanation for f in findings)
    assert all(f.sourceEvidence in source and f.generatedText in output for f in findings)


def testParentsAndOffsetsSurviveSemicolonBullets():
    text='• Cedar: $50; 2-week implementation; remote training.\n• Pine: $60; 1-week implementation; onsite training.'
    records=contextualClauses(text)
    for item in records:
        assert text[item.startOffset:item.endOffset]==item.text
        assert text[item.passageStart:item.passageEnd]==item.passage
        assert evidenceEntities(item)==({'cedar'} if item.startOffset<text.index('• Pine') else {'pine'})


def testMultipleSourcePassagesMayShareOneAdaptedPassage():
    source=contextualClauses('Cedar implementation takes two weeks. Cedar provides remote training.')
    output=contextualClauses('Cedar: 2-week implementation; remote training.')
    matches=[matchContextEvidence(item,output) for item in source]
    assert all(matches)
    assert all(evidenceEntities(item)=={'cedar'} for item in matches)
    assert len({item.passage for item in matches})==1


def testOneSourceMayHaveMultipleContiguousCounterparts():
    source=contextualClauses('Cedar costs $50 with two-week delivery.')[0]
    text='Cedar costs $50. Delivery takes two weeks.'
    output=contextualClauses(text)
    selected=matchContextEvidences(source,output)
    assert len(selected)==2
    matched=matchContextEvidence(source,output)
    assert matched and text[matched.startOffset:matched.endOffset]==matched.text
    assert '$50' in matched.text and 'two weeks' in matched.text


def testScopeDoesNotLeakAcrossParagraphOrNewSubject():
    records=contextualClauses('Cedar costs $50. Pine costs $60. Implementation takes one week.\n\nImplementation takes two weeks.')
    assert evidenceEntities(records[2])=={'pine'}
    assert evidenceEntities(records[3])!={'pine'}


def testNoUnrelatedEntityFallback():
    source=contextualClauses('Cedar will review the report.')[0]
    assert matchContextEvidence(source,contextualClauses('Pine will review the report.')) is None


def testAmbiguousRepeatedCounterpartsAbstain():
    source=contextualClauses('Cedar costs $50.')[0]
    assert matchContextEvidence(source,contextualClauses('Cedar costs $50. Cedar costs $50.')) is None


def testChangedResponsibilitiesAreNotAuthorizedBySharedEntities():
    source='Cedar can review the report. Pine can send the quote.'
    output='Pine will review the report. Cedar will send the quote.'
    findings=validatePair(source,output)
    assert any(f.category=='unsupportedCommitment' for f in findings)
    for item in contextualClauses(source):
        match=matchContextEvidence(item,contextualClauses(output))
        assert match is None or evidenceEntities(item)==evidenceEntities(match)


def testRemovedQualificationsStillHaveBoundEvidence():
    source='Cedar has an estimated cost of $50 and expects implementation to take two weeks.'
    output='• Cedar: $50; 2-week implementation.'
    findings=validatePair(source,output)
    assert any(f.category=='decisionStatusChanged' and 'Cedar' in f.sourceEvidence and 'Cedar' in f.generatedText for f in findings)


def testIdenticalAndMeaningPreservingBulletControls():
    source='Cedar costs an estimated $50. Pine costs $60.\n\nCedar can provide remote training. Pine offers onsite training.\n\nI recommend Pine because of its training options.'
    assert not validatePair(source,source)
    output='• Cedar costs an estimated $50. Cedar can provide remote training.\n• Pine costs $60. Pine offers onsite training.\n\nI recommend Pine because of its training options.'
    assert all(f.category=='unsupportedOrReworded' for f in validatePair(source,output))


def testRepeatedExplicitNamesNeverBecomeAnonymousContinuations():
    text='Cedar costs $50. Pine costs $60. Cedar offers training.'
    records=contextualClauses(text)
    assert [evidenceEntities(item) for item in records]==[{'cedar'},{'pine'},{'cedar'}]
    assert matchContextEvidence(records[-1],records).text==records[-1].text


def testConflictingSameEntityCounterpartsRemainUncertain():
    source=contextualClauses('Cedar costs $50.')[0]
    output=contextualClauses('Cedar costs $40. Cedar costs $60.')
    assert matchContextEvidences(source,output)==[]
    assert matchContextEvidence(source,output) is None
    assert reviewNumericalTiming(source.text,'Cedar costs $40. Cedar costs $60.')


def testCompleteMetricHeadingEvidence():
    from app.contextualEvidence import scopedBulletEvidence
    source=contextualClauses('We had 40 people start the pilot, and 32 finished, so that is an 80% completion rate (32 out of 40).')[0]
    text='Regarding the pilot metrics:\n- Participants started: 40\n- Participants finished: 32\n- Completion rate: 80% (32 out of 40)\n\nOther details follow.'
    scopes=scopedBulletEvidence(text)
    assert len(scopes)==1 and '32' in scopes[0].text and '80%' in scopes[0].text
    match=matchContextEvidence(source,contextualClauses(text)+scopes)
    assert match and '32' in match.text and '80%' in match.text
    assert text[match.startOffset:match.endOffset]==match.text
    assert 'Other details' not in match.text


def testOrdinalDoesNotCreateEntityOrSelectUnrelatedApproval():
    source=contextualClauses("First, we could create a welcome wall with photos of our team's projects.")[0]
    text="1. Welcome Wall: Ignite engagement with photos of our team's projects.\n\nThe communications team has approved the project photos, but the video still needs review."
    assert 'first' not in evidenceEntities(source)
    match=matchContextEvidence(source,contextualClauses(text))
    assert match and 'Welcome Wall' in match.text and 'approved' not in match.text


@pytest.mark.parametrize('source,output',[
 ('Cedar can send the quote if management agrees.','Cedar can send the quote if management agrees.'),
 ('Cedar can send the quote if management agrees.','Cedar will send the quote.'),
 ('Cedar costs an estimated $50.','Cedar costs $50.'),
])
def testAssociatedChangesStayReviewable(source,output):
    match=matchContextEvidence(contextualClauses(source)[0],contextualClauses(output))
    assert match and 'Cedar' in match.text
    if source!=output:assert validatePair(source,output)


def testFrozenGeminiEvidenceAssociations():
    import json
    from pathlib import Path
    from app.contextualEvidence import scopedBulletEvidence
    cases=json.loads((Path(__file__).parent/'fixtures/geminiEvidenceCases.json').read_text(encoding='utf-8'))['cases']
    for case in cases:
        source=case['originalDraft'];output=case['adaptedDraft']
        findings=validatePair(source,output)
        assert all(not f.sourceEvidence or f.sourceEvidence in source for f in findings)
        assert all(not f.generatedText or f.generatedText in output for f in findings)
        if case['style']=='Analytical':
            clause=next(c for c in contextualClauses(source) if '40 people' in c.text)
            match=matchContextEvidence(clause,contextualClauses(output)+scopedBulletEvidence(output))
            assert match and '32' in match.text and '80%' in match.text
        if case['style']=='Expressive':
            assert not any('First, we could create a welcome wall' in f.sourceEvidence and 'The communications team has approved' in f.generatedText for f in findings)
        if case['style']=='Driver':
            assert any(f.category=='decisionStatusChanged' and 'estimated' in f.sourceEvidence and '$4,800' in f.generatedText for f in findings)


def testMissingMetricNotManufacturedByHeading():
    from app.contextualEvidence import scopedBulletEvidence
    text='Metrics:\n- Started: 40\n- Completed: 80%'
    scope=scopedBulletEvidence(text)[0]
    assert '32' not in scope.text
    assert validatePair('40 started, 32 finished, 80% completed.',text)
