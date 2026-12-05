import {it,expect} from 'vitest';
import {reviewActivities} from './reviewActivities';
import {educationalLessons} from './educationalLessons';
import {reviewPresentation} from './reviewPresentation';
import {courseGuidance} from './courseGuidance';
import type {WritingStyle} from './readerState';
function build(a:string,b:string,style:WritingStyle,category='commitmentStrengthChanged'){
 const checks=[{category,sourceEvidence:a,generatedText:b,severity:'warning' as const,reviewMethod:'deterministic' as const,explanation:'Potential concern',suggestedAction:'Review'}];
 return reviewActivities(a,b,style,educationalLessons(a,b,style,checks)[0],reviewPresentation(checks,a,b).material);
}
it.each(['Analytical','Amiable','Driver','Expressive'] as WritingStyle[])('supports wording, difference and intention for %s without changing source',style=>{
 const a='I can send the report if you agree.';
 const wording=reviewActivities(a,a,style,educationalLessons(a,a,style)[0],[]);expect(wording.some(x=>x.type==='wording')).toBe(true);expect(wording.find(x=>x.type==='wording')?.practice).toBe(true);
 const difference=build('I can send the report.','I will send the report.',style);expect(difference[0].type).toBe('difference');expect(difference[0].feedback[0]).toContain('definite commitment');
 const intention=build(a,'I will send the report.',style,'conditionChanged');expect(intention.some(x=>x.type==='intention')).toBe(true);const q=intention.find(x=>x.type==='intention')!;expect(q.answer).toBe(null);expect(q.feedback[1]).toMatch(/edit/i);expect(q.feedback[2]).toContain('unresolved');
 for(const item of [...wording,...difference,...intention]){expect(item.feedback).toHaveLength(item.choices.length);if(item.courseBullet)expect(courseGuidance(style)).toContain(item.courseBullet);}
});
it.each([
 ['Analytical','The schedule depends on completing review.'],['Amiable','I appreciate your patience with the change.'],['Driver','Please approve the workshop proposal.'],['Expressive','Our goal is to introduce visitors to the workshop.'],
] as const)('supports grounded organization for %s',(style,passage)=>{
 const a='The workshop has three sessions.\n\n'+passage;
 const activities=reviewActivities(a,a,style,educationalLessons(a,a,style)[0],[]);const q=activities.find(x=>x.type==='organization')!;expect(q.practice).toBe(false);expect(q.choices).toContain(passage);expect(q.feedback[q.answer!]).toContain('may help');
});
it('keeps uncertainty out of correct-answer keys and avoids duplicate concepts',()=>{
 const a='I can send the report.',b='I will send the report.';
 const activities=build(a,b,'Driver');expect(activities.filter(x=>x.concernId)).toHaveLength(1);
 const groups=reviewPresentation([{category:'commitmentStrengthChanged',sourceEvidence:'missing',generatedText:b,severity:'warning',reviewMethod:'deterministic',explanation:'match is tentative',suggestedAction:'Review'}],a,b);
 expect(reviewActivities(a,b,'Driver',educationalLessons(a,b,'Driver',[],false)[0],groups.uncertain).some(x=>x.type==='difference'||x.type==='intention')).toBe(false);
});
it('does not force three activities from insufficient evidence',()=>{
 const a='Hello.';const activities=reviewActivities(a,a,'Analytical',educationalLessons(a,a,'Analytical')[0],[]);expect(activities).toHaveLength(2);expect(activities.every(a=>a.practice)).toBe(true);
});

it.each(['Analytical','Amiable','Driver','Expressive'] as WritingStyle[])('provides three distinct practices for a supported offer in %s and never exceeds three',style=>{
 const a='I can prepare a preliminary presentation by Friday if you would like to review the ideas.';
 const activities=reviewActivities(a,a,style,educationalLessons(a,a,style)[0],[]);
 expect(activities).toHaveLength(3);expect(new Set(activities.map(x=>x.id)).size).toBe(3);expect(activities.some(x=>x.id==='organizationPractice')).toBe(true);expect(activities.some(x=>x.id==='coursePractice')).toBe(true);
 for(const activity of activities)expect(courseGuidance(style)).toContain(activity.courseBullet);
 expect(build('I can send the report.','I will send the report.',style).length).toBeLessThanOrEqual(3);
});

const offerCases=[
 {source:'I can prepare the report.',offer:true},
 {source:"I can't prepare the report.",offer:false},
 {source:'I can’t prepare the report.',offer:false},
 {source:'I cannot prepare the report.',offer:false},
 {source:'I can prepare the report if management agrees.',offer:true},
 {source:"I can't prepare the report unless management agrees.",offer:false},
 {source:'I could prepare the report.',offer:false},
 {source:"I couldn't prepare the report.",offer:false},
 {source:'I couldn’t prepare the report.',offer:false},
 {source:'I can not prepare the report.',offer:false},
 {source:'I can never prepare the report.',offer:false},
 {source:'I can no longer prepare the report.',offer:false},
];
for(const style of ['Analytical','Amiable','Driver','Expressive'] as WritingStyle[]) {
 it.each(offerCases)(`preserves polarity and conditions for ${style}: $source`,({source,offer})=>{
  const activities=reviewActivities(source,source,style,educationalLessons(source,source,style)[0],[]);
  const wording=activities.find(item=>item.id==='wording');
  if(offer) {
   expect(wording).toBeDefined();expect(wording!.example).toBe('Original: '+source);
   expect(wording!.choices).toEqual([source.replace('I can','I will'),source.replace('I can',"I'd be happy to")]);
   expect(wording!.answer).toBe(1);expect(wording!.feedback[0]).toContain('commitment');
   if(source.includes('if management agrees'))expect(wording!.choices.every(choice=>choice.endsWith('if management agrees.'))).toBe(true);
  } else {
   expect(wording).toBeUndefined();
   expect(activities.some(item=>item.id==='organizationPractice')).toBe(true);
   expect(activities.every(item=>item.practice)).toBe(true);
   expect(activities.every(item=>!item.example.startsWith('Original:'))).toBe(true);
  }
  expect(activities.length).toBeLessThanOrEqual(3);
  for(const item of activities) {
   expect(item.choices.join(' ')).not.toMatch(/will['’]t|happy to['’]t/);
   expect(item.feedback).toHaveLength(item.choices.length);
   expect(courseGuidance(style)).toContain(item.courseBullet);
  }
 });
 it('does not turn a negated modal into a graded positive-commitment distinction for '+style,()=>{
  const activities=build('I could not prepare the report.','I will not prepare the report.',style);
  expect(activities.some(item=>item.type==='difference')).toBe(false);
 });
 it('skips a negative sentence and uses a subsequent affirmative offer for '+style,()=>{
  const source="I can't prepare the report. I can send the figures if management agrees.";
  const wording=reviewActivities(source,source,style,educationalLessons(source,source,style)[0],[]).find(item=>item.id==='wording')!;
  expect(wording.example).toBe('Original: I can send the figures if management agrees.');
  expect(wording.choices[1]).toBe("I'd be happy to send the figures if management agrees.");
 });
}
