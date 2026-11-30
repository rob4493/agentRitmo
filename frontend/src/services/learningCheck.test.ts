import {it,expect} from 'vitest';
import {educationalLessons} from './educationalLessons';
import {learningCheck} from './learningCheck';

it.each([
 ['Analytical','The schedule depends on completing the review.','reason or dependency'],
 ['Amiable','I appreciate your patience with the change.','consideration or appreciation'],
 ['Driver','Please approve the workshop proposal.','recommendation or decision request'],
 ['Expressive','Our goal is to introduce visitors to the workshop.','framing idea'],
] as const)('grounds one %s activity in the selected exact example',(style,source,skill)=>{
 const [lesson]=educationalLessons(source,source,style);
 const activity=learningCheck(lesson,style);
 expect(activity.general).toBe(false);expect(activity.choices).toHaveLength(2);expect(activity.choices[activity.answer]).toContain(skill);expect(activity.feedback).toBeTruthy();expect(lesson.original).toBe(source);
});
it('uses a clearly general style-linked exercise for unsupported or stale lessons',()=>{
 for(const current of [true,false]){
 const [lesson]=educationalLessons('Hello.','Hello.','Analytical',[],current);
 const activity=learningCheck(lesson,'Analytical');expect(activity.general).toBe(true);expect(activity.question).toContain('Analytical');expect(activity.feedback).toContain('facts and reasoning');
 }
});
it('does not turn a concern into a proven error or fabricate alternative email wording',()=>{
 const [lesson]=educationalLessons('I can send it.','I will send it.','Amiable',[{category:'commitmentStrengthChanged',sourceEvidence:'I can send it.',generatedText:'I will send it.',severity:'warning',reviewMethod:'deterministic',explanation:'Potential change',suggestedAction:'Review'}]);
 const before=JSON.stringify(lesson);const activity=learningCheck(lesson,'Amiable');expect(activity.general).toBe(true);expect(JSON.stringify(lesson)).toBe(before);expect(activity.choices.join(' ')).not.toContain('I will send it');
});
it('teaches organization even when a separate preservation concern exists',()=>{
 const [lesson]=educationalLessons('Alder costs $80. Linden costs $90.','- Alder: $80.\n- Linden: $90.','Driver');
 const activity=learningCheck(lesson,'Driver');expect(activity.general).toBe(false);expect(activity.feedback).toContain('does not establish');
});
