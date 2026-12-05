import {it,expect} from 'vitest';
import fixtures from '../../../backend/tests/fixtures/geminiEducationCases.json';
import {educationalLessons} from './educationalLessons';
import {educationalConcernKind,educationalEvidenceSupported} from './reviewComparison';
import {reviewPresentation} from './reviewPresentation';
import {reviewActivities} from './reviewActivities';
import {intentionQuestions} from './intentionQuestions';
import {courseGuidance} from './courseGuidance';
import type {Finding} from '../types/contracts';
import type {WritingStyle} from './readerState';
const finding=(a:string,b:string,category='decisionStatusChanged'):Finding=>({sourceEvidence:a,generatedText:b,category,severity:'warning',explanation:'Potential change',suggestedAction:'Review',reviewMethod:'deterministic'});
function inspect(c:typeof fixtures.cases[number]) {
 const findings=c.validation.findings as Finding[],style=c.style as WritingStyle;
 const lessons=educationalLessons(c.originalDraft,c.adaptedDraft,style,findings);
 const presentation=reviewPresentation(findings,c.originalDraft,c.adaptedDraft);
 return {lessons,presentation,questions:intentionQuestions(presentation.material,c.originalDraft,c.adaptedDraft),activities:reviewActivities(c.originalDraft,c.adaptedDraft,style,lessons[0],presentation.material)};
}
it.each(fixtures.cases)('uses reliable educational evidence without discarding findings: $id',c=>{
 const snapshot=JSON.stringify(c),result=inspect(c),style=c.style as WritingStyle;
 expect(result.presentation.records).toHaveLength(c.validation.findings.length);
 expect(JSON.stringify(c)).toBe(snapshot);
 expect(result.activities.length).toBeGreaterThanOrEqual(3);expect(result.activities.length).toBeLessThanOrEqual(4);
 for(const lesson of result.lessons) {
  if(lesson.original)expect(c.originalDraft).toContain(lesson.original);
  if(lesson.adapted)expect(c.adaptedDraft).toContain(lesson.adapted);
  expect(courseGuidance(style)).toContain(lesson.courseBullet);
 }
 for(const activity of result.activities) {
  expect(activity.feedback).toHaveLength(activity.choices.length);
  expect(courseGuidance(style)).toContain(activity.courseBullet);
  expect(activity.choices.join(' ')).not.toMatch(/will['’]t|happy to['’]t/);
  if(activity.type==='intention'){expect(activity.answer).toBe(null);expect(activity.feedback[1]).toMatch(/edit/i);expect(activity.feedback[2]).toContain('unresolved');}
 }
 if(c.id==='comparison-vendor') {
  expect(result.lessons[0].title).toBe('Keep the intended condition');
  expect(result.lessons[0].original).toContain("if you'd like");
  expect(result.questions).toHaveLength(1);expect(result.questions[0].question).toContain('condition');
  expect(result.lessons.some(l=>l.original?.includes("haven't booked"))).toBe(false);
 }
 if(c.id==='baseline-vendor')expect(result.questions[0].question).toContain('estimate');
 if(c.id==='comparison-atlas'||c.id==='baseline-atlas')expect(result.questions[0].original).toContain("I'm planning to send");
 if(c.id==='comparison-schedule')expect(result.lessons[0].title).toBe('Be warm without adding promises');
 if(c.id==='baseline-schedule')expect(result.lessons[0].type).toBe('strength');
 if(c.id==='comparison-showcase') {
  expect(result.lessons[0].type).toBe('practice');expect(result.questions).toHaveLength(0);
  expect(result.presentation.material.length).toBeGreaterThan(0);
 }
});
it('recognizes preserved booking cues only for educational eligibility, not final approval',()=>{
 const a="I haven't booked anything yet because I wanted your approval first.",b='Pending your approval, nothing is booked.';
 expect(educationalConcernKind(finding(a,b),a,b)).toBe('retained');
 expect(educationalConcernKind(finding(a,'Your approval is granted and the venue is booked.'),a,'Your approval is granted and the venue is booked.')).not.toBe('retained');
});
it('rejects incomplete split approval evidence even when every quotation is exact',()=>{
 const a='The illustrations are approved, but the recording still needs review.';
 const b='Illustrations (approved).\nRecording (still needs review).';
 expect(educationalEvidenceSupported(a,b,a,'Illustrations (approved).')).toBe(false);
});
it('does not promote tentative matching into a corrective lesson or answer key',()=>{
 const a='I can send the report.',b='I will send the report.';
 const f={...finding(a,b,'commitmentStrengthChanged'),explanation:'The match is tentative.'};
 const lessons=educationalLessons(a,b,'Driver',[f]);expect(lessons.every(l=>l.type!=='corrective')).toBe(true);
 const groups=reviewPresentation([f],a,b);expect(groups.uncertain).toHaveLength(1);
 expect(reviewActivities(a,b,'Driver',lessons[0],groups.material).some(x=>x.type==='difference')).toBe(false);
});
it('supports changed approvals as questions without declaring equivalent paraphrases wrong',()=>{
 const a='Approval is pending.',b='Approval is granted.';
 const groups=reviewPresentation([finding(a,b)],a,b);
 const lessons=educationalLessons(a,b,'Driver',[finding(a,b)]);
 const activities=reviewActivities(a,b,'Driver',lessons[0],groups.material);
 expect(activities.some(q=>q.type==='difference'||q.type==='intention')).toBe(true);
});


it('does not call a negated acknowledgement an existing Amiable strength',()=>{
 const text='Nobody mentioned any concerns about the schedule.';
 expect(educationalLessons(text,text,'Amiable')[0].type).toBe('practice');
});
it.each(['Analytical','Amiable','Driver','Expressive'] as WritingStyle[])('retains an exact graded difference and ungraded intention for %s',style=>{
 const a='I may send the report.',b='I will send the report.';
 const f=finding(a,b,'commitmentStrengthChanged');
 const lessons=educationalLessons(a,b,style,[f]);
 const groups=reviewPresentation([f],a,b);
 const activities=reviewActivities(a,b,style,lessons[0],groups.material);
 expect(activities[0].type).toBe('difference');expect(activities[0].example).toContain(a);expect(activities[0].example).toContain(b);
 expect(activities[0].feedback[0]).toContain('commitment');
 expect(activities.filter(x=>x.concernId)).toHaveLength(1);
});

it.each(['Analytical','Amiable','Driver','Expressive'] as WritingStyle[])('uses a neutral ungraded question for rephrased conditions in %s',style=>{
 const a='I can arrange a visit if you are interested.',b='I can arrange a visit if needed.';
 const f=finding(a,b,'conditionChanged');
 const lessons=educationalLessons(a,b,style,[f]);
 expect(lessons.some(l=>l.type==='corrective')).toBe(false);
 const groups=reviewPresentation([f],a,b);
 const activity=reviewActivities(a,b,style,lessons[0],groups.material).find(x=>x.type==='intention')!;
 expect(activity.answer).toBe(null);expect(activity.question).toContain('if you are interested');
 expect(activity.choices[2]).toContain('not sure');
 expect(activity.feedback[1]).toContain('revalidate');
});
