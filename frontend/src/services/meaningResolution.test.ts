import {it,expect} from 'vitest';
import fixtures from '../../../backend/tests/fixtures/geminiEducationCases.json';
import {meaningResolutions,restoreMeaning,hasUnresolvedMeaning,sourceIntentionPending,withResolutionActivity} from './meaningResolution';
import {initialReview,validateDraft,approveDraft,changeDraft,canCopyApprovedDraft} from './reviewState';
import {createReviewRequestGate} from './reviewRequests';
import {reviewPresentation} from './reviewPresentation';
import {educationalLessons} from './educationalLessons';
import {reviewActivities} from './reviewActivities';
import type {Finding} from '../types/contracts';
import type {WritingStyle} from './readerState';
const warning=(a:string,b:string,category='commitmentStrengthChanged'):Finding=>({sourceEvidence:a,generatedText:b,category,severity:'warning',reviewMethod:'deterministic',explanation:'Potential related change',suggestedAction:'Review'});
it.each(fixtures.cases)('handles saved $id without inferring corrections from weak evidence',c=>{
 const findings=c.validation.findings as Finding[],snapshot=JSON.stringify(c);
 const items=meaningResolutions(c.originalDraft,c.adaptedDraft,findings);
 for(const item of items){
  const updated=restoreMeaning(c.originalDraft,c.adaptedDraft,item)!;
  expect(updated).toContain(item.original);expect(updated).not.toContain(item.adapted);
  expect(updated).toBe(c.adaptedDraft.replace(item.adapted,item.original));
  expect(restoreMeaning(c.originalDraft+' edited',c.adaptedDraft,item)).toBe(null);
  expect(restoreMeaning(c.originalDraft,c.adaptedDraft+' edited',item)).toBe(null);
 }
 if(['baseline-atlas','comparison-atlas','comparison-schedule','comparison-vendor'].includes(c.id))expect(items.length).toBeGreaterThan(0);
 if(c.id.includes('showcase'))expect(items).toHaveLength(0);
 const lesson=educationalLessons(c.originalDraft,c.adaptedDraft,c.style as WritingStyle,findings)[0];
 const groups=reviewPresentation(findings,c.originalDraft,c.adaptedDraft);
 const activities=withResolutionActivity(reviewActivities(c.originalDraft,c.adaptedDraft,c.style as WritingStyle,lesson,groups.material),items,c.style as WritingStyle);
 expect(activities.length).toBeLessThanOrEqual(4);
 if(items.length){expect(activities[0].type).toBe('intention');expect(activities[0].answer).toBe(null);}
 expect(JSON.stringify(c)).toBe(snapshot);
});
it.each([
 ['I can send the report.','I will send the report.','commitmentStrengthChanged'],
 ['We could display the model.','We will display the model.','commitmentStrengthChanged'],
 ["Cedar's estimated cost is $80.","Cedar's cost is $80.",'decisionStatusChanged'],
 ["Cedar's estimated cost is $80.","Cedar's confirmed cost is $80.",'decisionStatusChanged'],
 ['The proposed launch is Friday.','The approved launch is Friday.','decisionStatusChanged'],
 ['I can send the report if management agrees.','I can send the report.','conditionChanged'],
 ["I'm planning to share an update after the meeting.",'I will share an update right after the meeting.','unsupportedCommitment'],
])('restores an exact unique source-backed passage: %s',(a,b,category)=>{
 const items=meaningResolutions(a,b,[warning(a,b,category)]);expect(items).toHaveLength(1);
 expect(restoreMeaning(a,b,items[0])).toBe(a);
 expect(hasUnresolvedMeaning(a,b,[warning(a,b,category)])).toBe(true);
 expect(hasUnresolvedMeaning(a,a,[])).toBe(false);
});
it.each([
 ['I can send the report.','Pine will review a report.'],
 ['Cedar has an estimated cost of $80.','Pine has a cost of $90.'],
 ["I can't send the report.",'I will send the report.'],
 ['I can send the report. I can send the report.','I will send the report.'],
 ['We could show the photos.','The photos are approved.'],
])('does not patch an unrelated, negated, repeated or ambiguous association', (a,b)=>{
 expect(meaningResolutions(a,b,[warning(a,b)])).toHaveLength(0);
});
it('keeps tentative matches manual rather than blocking every warning',()=>{
 const a='I can send the report.',b='I will send the report.';
 const f={...warning(a,b),explanation:'The match is tentative.'};
 expect(meaningResolutions(a,b,[f])).toHaveLength(0);expect(hasUnresolvedMeaning(a,b,[f])).toBe(false);
});
it('requires a meaningful source edit of the selected passage for changed intentions',()=>{
 const passage='I can send the report if approved.';const source='Hi Taylor,\n'+passage+'\nThanks, Morgan';const intent={source,passage};
 expect(sourceIntentionPending(intent,source)).toBe(true);
 expect(sourceIntentionPending(intent,source+' Extra words.')).toBe(true);
 expect(sourceIntentionPending(intent,source.replace(passage,''))).toBe(true);
 expect(sourceIntentionPending(intent,source.replace(passage,'I will send the report tomorrow.'))).toBe(false);
 expect(sourceIntentionPending(intent,source.replace(passage,'I approve.'))).toBe(false);
});
it('keeps approval revoked after restoration/revalidation and protects stale callbacks',()=>{
 const a='I can send the report.',b='I will send the report.',checks=[warning(a,b)];
 let review=approveDraft(validateDraft(initialReview));
 expect(canCopyApprovedDraft(review)&&!hasUnresolvedMeaning(a,b,checks)).toBe(false);
 const gate=createReviewRequestGate(),old=gate.begin();review=changeDraft(review);gate.invalidate();
 expect(gate.isCurrent(old)).toBe(false);expect(canCopyApprovedDraft(review)).toBe(false);
 review=validateDraft(review);expect(canCopyApprovedDraft(review)).toBe(false);
 review=approveDraft(review);expect(canCopyApprovedDraft(review)&&!hasUnresolvedMeaning(a,a,[])).toBe(true);
});
