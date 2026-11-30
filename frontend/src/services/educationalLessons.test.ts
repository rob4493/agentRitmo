import {it,expect} from 'vitest';
import {educationalLessons,lessonExplanation} from './educationalLessons';
import {courseGuidance} from './courseGuidance';
import type {WritingStyle} from './readerState';
import type {Finding} from '../types/contracts';
const warning=(sourceEvidence:string,generatedText:string,category='commitmentStrengthChanged'):Finding=>({sourceEvidence,generatedText,category,severity:'warning',explanation:'Internal warning wording that must not become the lesson.',suggestedAction:'Check this.',reviewMethod:'deterministic'});

it('teaches a successful local paragraph technique',()=>{
 const [lesson]=educationalLessons('The turbine is offline. A sensor needs review.','The turbine is offline.\n\nA sensor needs review.','Analytical');
 expect(lesson.type).toBe('observed');expect(lesson.courseBullet).toBe('Structure and logic is important');expect(lesson.why).toContain('may');expect(lesson.apply).toBeTruthy();
});
it('teaches from the supplied Expressive concern without praising it',()=>{
 const original='Four students have proposed interactive technology demonstrations.';
 const adapted='Four students are stepping up to deliver interactive technology demonstrations.';
 const [lesson]=educationalLessons(original,adapted,'Expressive',[warning(original,adapted,'decisionStatusChanged')]);
 expect(lesson.type).toBe('corrective');expect(lesson.title).toBe('Balance enthusiasm with accuracy');expect(lesson.courseBullet).toBe('Use an energetic and enthusiastic tone');expect(lesson.original).toBe(original);expect(lesson.adapted).toBe(adapted);expect(lesson.apply).toContain('proposed activity');expect(lesson.note).toContain('potential concern');
});
it.each(['Expressive','Amiable','Driver','Analytical'] as WritingStyle[])('makes a course-linked correction for %s with unfamiliar evidence',style=>{
 const a='I can arrange the equipment if needed.',b='I will arrange the equipment.';
 const [lesson]=educationalLessons(a,b,style,[warning(a,b)]);
 expect(lesson.type).toBe('corrective');expect(courseGuidance(style)).toContain(lesson.courseBullet);expect(lesson.why).not.toContain('Internal warning');expect(lesson.apply).toBeTruthy();
});
it('keeps an observation alongside an unrelated preservation concern',()=>{
 const a='The sensor needs review. The pump is offline.\n\nThe estimate is $80.';
 const b='The sensor needs review.\n\nThe pump is offline.\n\nThe cost is $80.';
 const lessons=educationalLessons(a,b,'Analytical',[warning('The estimate is $80.','The cost is $80.','decisionStatusChanged')]);
 expect(lessons.map(item=>item.type)).toEqual(['observed','corrective']);expect(lessons[0].original).toBe('The sensor needs review. The pump is offline.');expect(lessons[0].note).not.toContain('a concern affects this wording');
});
it('can teach comparison layout while correcting an overlapping estimate change',()=>{
 const a='Option Cedar has an estimated cost of $480. Option Pine costs $520.';
 const b='- Option Cedar costs $480.\n- Option Pine costs $520.';
 const lessons=educationalLessons(a,b,'Driver',[warning('Option Cedar has an estimated cost of $480.','Option Cedar costs $480.','decisionStatusChanged')]);
 expect(lessons.map(item=>item.type)).toEqual(['observed','corrective']);expect(lessons[0].courseBullet).toBe('Provide options to make the decision easy');expect(lessons[0].note).toContain('Presentation only');expect(lessons[0].why).toContain('does not confirm');
});
it('does not call invented options an existing-options technique',()=>{
 const a='Option Cedar costs $80. Option Pine costs $90.';
 const b='- Option Cedar costs $80.\n- Option Elm costs $90.';
 expect(educationalLessons(a,b,'Driver').map(item=>item.type)).toEqual(['practice']);
});
it('describes an existing thank-you change without inventing appreciation',()=>{
 const [lesson]=educationalLessons('Thanks for your help.','Thank you for your help.','Amiable');
 expect(lesson.type).toBe('observed');expect(lesson.original).toBe('Thanks for your help.');expect(lesson.adapted).toBe('Thank you for your help.');
});
it.each(['Expressive','Amiable','Driver','Analytical'] as WritingStyle[])('provides honest practice guidance for unchanged or unrecognized %s writing',style=>{
 for(const [a,b] of [['Same original.','Same original.'],['We have an update.','Here is an update.']]) {
  const [lesson]=educationalLessons(a,b,style);expect(lesson.type).toBe('practice');expect(lesson.original).toBe(null);expect(lesson.adapted).toBe(null);expect(courseGuidance(style)).toContain(lesson.courseBullet);expect(lesson.note).toContain('not an observation');expect(lesson.apply).toBeTruthy();
 }
});
it.each(['absent','missingAdapted','repeated','sameEvidence'])('does not fabricate corrective evidence for %s',kind=>{
 const a=kind==='repeated'?'I can send it. I can send it.':'I can send it.';const b='I will send it.';
 const item=kind==='absent'?warning('Not here.',b):kind==='missingAdapted'?warning('I can send it.',''):kind==='sameEvidence'?warning('I can send it.','I can send it.'):warning('I can send it.',b);
 expect(educationalLessons(a,b,'Amiable',[item])[0].type).toBe('practice');
});
it('deduplicates teaching principles while leaving input findings unchanged',()=>{
 const a='I can send the invoice.',b='I will send the invoice.';const item=warning(a,b);const warnings=[item,{...item},{...item,category:'conditionChanged'}];const frozen=JSON.stringify(warnings);
 const lessons=educationalLessons(a,b,'Amiable',warnings);expect(lessons).toHaveLength(1);expect(lessons[0].type).toBe('corrective');expect(JSON.stringify(warnings)).toBe(frozen);
});
it('uses paired concerns when no structural technique is supported and never exceeds two',()=>{
 const a='I can send the quote.\n\nThe estimated cost is $80.\n\nPlease approve the venue.';
 const b='Please approve the venue.\n\nI will send the quote.\n\nThe cost is $80.';
 const lessons=educationalLessons(a,b,'Amiable',[warning('The estimated cost is $80.','The cost is $80.','decisionStatusChanged'),warning('I can send the quote.','I will send the quote.')]);
 expect(lessons).toHaveLength(2);expect(lessons.every(item=>item.type==='corrective')).toBe(true);expect(lessons.some(item=>item.title==='Be warm without adding promises')).toBe(true);
});
it('uses only current exact quotations, including Unicode, after a user edit',()=>{
 const a='Élodie can send the 🥁 quote.',b='Élodie will send the 🥁 quote.';
 const warnings=[warning(a,b)];const [first]=educationalLessons(a,b,'Amiable',warnings);
 expect(a.includes(first.original!)).toBe(true);expect(b.includes(first.adapted!)).toBe(true);
 const [edited]=educationalLessons(a,'Élodie may send a revised quote.','Amiable',warnings);expect(edited.type).toBe('practice');expect(edited.original).toBe(null);
 const [pending]=educationalLessons(a,b,'Amiable',warnings,false);expect(pending.type).toBe('practice');
});
it('does not require a style or attribute a course bullet when none is selected',()=>{
 const [lesson]=educationalLessons('A.','B.',null);expect(lesson.type).toBe('practice');expect(lesson.courseBullet).toBe(null);expect(lesson.apply).toContain('continue without a style');
});


const supplierOriginal=`Hi Taylor,

TaskFlow provided an estimated annual cost of $3,600 and expects implementation to take two weeks. ProjectHub quoted $4,200 annually with an expected implementation time of one week.

TaskFlow can provide remote training. ProjectHub offers both remote and in-person training.

I recommend ProjectHub because of its shorter expected implementation time and additional training options.

Neither platform has been approved. I can arrange a demonstration next Wednesday if you are interested.

Thanks,
Morgan`;
const supplierAdapted=`Taylor,

Two options with distinct outcomes:

• ProjectHub: $4,200/year; 1-week implementation; remote + in-person training.
• TaskFlow: $3,600/year; 2-week implementation; remote training only.

ProjectHub supports the faster timeline and broader training. Neither is approved yet.

I can arrange a demo next Wednesday if needed.`;
it('teaches the actual named supplier comparison before a condition correction',()=>{
 const source='I can arrange a demonstration next Wednesday if you are interested.';
 const output='I can arrange a demo next Wednesday if needed.';
 const checks=[warning(source,output,'conditionChanged'),warning('ProjectHub quoted $4,200 annually with an expected implementation time of one week.','• ProjectHub: $4,200/year; 1-week implementation','decisionStatusChanged')];
 const frozen=JSON.stringify(checks);const lessons=educationalLessons(supplierOriginal,supplierAdapted,'Driver',checks);
 expect(lessons[0].title).toBe('Compare named alternatives clearly');expect(lessons[0].type).toBe('observed');expect(lessons[0].courseBullet).toBe('Provide options to make the decision easy');
 expect(lessons[0].original).toContain('TaskFlow');expect(lessons[0].adapted).toContain('ProjectHub');expect(lessons[0].note).toContain('Presentation only');
 expect(lessons[1].title).toBe('Keep the intended condition');expect(lessons[1].why).not.toContain('obligation');expect(JSON.stringify(checks)).toBe(frozen);
 for(const lesson of lessons){expect(supplierOriginal).toContain(lesson.original);expect(supplierAdapted).toContain(lesson.adapted);expect(lessonExplanation(lesson).split(/\s+/).length).toBeLessThanOrEqual(50);}
});
it.each(['Driver','Analytical'] as const)('recognizes unfamiliar named alternatives for %s',style=>{
 const a='Cobalt Works costs $200. Birch Studio costs $300.';const b='• Birch Studio: $300.\n• Cobalt Works: $200.';
 const [lesson]=educationalLessons(a,b,style);
 expect(lesson.type).toBe('observed');expect(lesson.title).toContain(style==='Driver'?'Compare':'Group');expect(courseGuidance(style)).toContain(lesson.courseBullet);
});
it('recognizes named comparison bullets without colons or Option',()=>{
 const [lesson]=educationalLessons('Alder costs $80. Linden costs $90.','- Alder costs $80.\n- Linden costs $90.','Driver');expect(lesson.type).toBe('observed');expect(lesson.title).toContain('Compare');
});
it.each(['Analytical','Expressive'] as const)('teaches retained-word list organization for %s',style=>{
 const a='We could show the garden model. We could display the solar prototype.';const b='• We could show the garden model.\n• We could display the solar prototype.';
 const [lesson]=educationalLessons(a,b,style);expect(lesson.type).toBe('observed');expect(lesson.original).toBe(a);expect(lesson.adapted).toBe(b);expect(lesson.why).not.toContain('enthusiastic');expect(courseGuidance(style)).toContain(lesson.courseBullet);
});
it.each([
 ['Amiable','I can help review the outline if useful.'],
 ['Amiable','I appreciate your patience with the change.'],
 ['Driver','I recommend the smaller display.'],
 ['Expressive','Imagine visitors exploring our existing prototypes.'],
] as const)('recognizes an exactly retained, reordered %s passage', (style,passage)=>{
 const detail='The display has three panels.';const original=detail+'\n\n'+passage;const adapted=passage+'\n\n'+detail;
 const [lesson]=educationalLessons(original,adapted,style);expect(lesson.type).toBe('observed');expect(lesson.original).toBe(passage);expect(lesson.adapted).toBe(passage);expect(lesson.note).toContain('not a check');
});
it('prefers a retained recommendation over a less certain comparison explanation',()=>{
 const recommendation='I recommend Linden.';
 const a='Alder costs $80. Linden costs $90.\n\n'+recommendation;
 const b=recommendation+'\n\n- Alder: $80.\n- Linden: $90.\n\nAlder costs $80. Linden costs $90.';
 expect(educationalLessons(a,b,'Driver')[0].title).toBe('Bring the existing recommendation forward');
});
it.each(['Driver','Amiable','Expressive','Analytical'] as const)('grounds a condition correction without inventing an obligation for %s',style=>{
 const a='I can arrange a visit if you are interested.',b='I can arrange a visit if needed.';
 const [lesson]=educationalLessons(a,b,style,[warning(a,b,'conditionChanged')]);
 expect(lesson.title).toBe('Keep the intended condition');expect(lesson.original).toBe(a);expect(lesson.adapted).toBe(b);expect(lessonExplanation(lesson)).not.toMatch(/obligation|promise/);expect(lessonExplanation(lesson).split(/\s+/).length).toBeLessThanOrEqual(50);
});
it('does not manufacture a condition lesson from a mismatched category',()=>{
 expect(educationalLessons('I can send the invoice.','I will send the invoice.','Driver',[warning('I can send the invoice.','I will send the invoice.','conditionChanged')])[0].type).toBe('practice');
});
it('does not claim a presentation technique merely from shared names or energetic words',()=>{
 expect(educationalLessons('The report mentions Alder and Linden.','- Alder: $80.\n- Linden: $90.','Driver')[0].type).toBe('practice');
 expect(educationalLessons('We may show a prototype.','Our amazing prototype will transform everything!','Expressive')[0].type).toBe('practice');
});
it('keeps a structural technique with an error warning without endorsing changed facts',()=>{
 const a='Alder costs an estimated $80. Linden costs $90.';const b='- Alder: $180.\n- Linden: $190.';
 const checks=[{...warning(a,b,'numericalChange'),severity:'error' as const}];
 const [lesson]=educationalLessons(a,b,'Driver',checks);expect(lesson.type).toBe('observed');expect(lesson.note).toContain('concern affects');expect(lesson.note).toContain('Presentation only');expect(lessonExplanation(lesson)).not.toMatch(/accurate comparison|preserved all|verified facts/);
});
it('does not reuse personalized comparisons before revalidation or after unsupported edits',()=>{
 const a='Alder costs $80. Linden costs $90.',b='- Alder: $80.\n- Linden: $90.';
 expect(educationalLessons(a,b,'Driver',[],false)[0].type).toBe('practice');
 expect(educationalLessons(a,'Nothing to compare.','Driver')[0].type).toBe('practice');
 expect(educationalLessons(a,a,'Driver')[0].type).toBe('practice');
});

it('does not claim a paragraph moved when its only order anchor is duplicated',()=>{
 const source='The display is ready.\n\nI recommend the smaller display.\n\nThe display is ready.';
 const output='I recommend the smaller display.\n\nThe display is ready.';
 const lesson=educationalLessons(source,output,'Driver')[0];expect(lesson.type).toBe('strength');expect(lesson.title).not.toMatch(/forward|earlier|moved/);
});


it.each([
 ['Analytical','I recommend the pilot because it provides a smaller initial scope.'],
 ['Amiable','I appreciate your patience during the transition.'],
 ['Driver','Please approve the pilot proposal.'],
 ['Expressive','Our goal is to give visitors a view of the workshop.'],
] as const)('teaches an existing %s skill without attributing it to Ritmo',(style,source)=>{
 const [lesson]=educationalLessons(source,source,style);
 expect(lesson.type).toBe('strength');expect(lesson.original).toBe(source);expect(lesson.adapted).toBe(null);expect(lesson.note).toContain('not an improvement');expect(courseGuidance(style)).toContain(lesson.courseBullet);expect(lessonExplanation(lesson)).toContain('original wording');expect(lesson.apply).toMatch(/next|Next/);
 expect(educationalLessons(source,source,style,[],false)[0].type).toBe('practice');
});
it('does not praise original evidence implicated by a material concern',()=>{
 const a='I recommend the pilot because the estimated cost is $80.',b='The pilot costs $80.';
 expect(educationalLessons(a,b,'Analytical',[warning(a,b,'qualificationChanged')]).some(l=>l.type==='strength')).toBe(false);
});
it('keeps unsupported and repeated evidence in general practice',()=>{
 const a='I appreciate your help. I appreciate your help.';
 expect(educationalLessons(a,a,'Amiable')[0].type).toBe('practice');
 expect(educationalLessons('Hi.','Hi.','Amiable')[0].type).toBe('practice');
});

it('personalizes the screenshot assumption as an existing Analytical strength',()=>{
 const source='The proposed date assumes that the remaining payment issues can be resolved before testing concludes.';
 const [lesson]=educationalLessons(source,'The date is still proposed.','Analytical');
 expect(lesson.type).toBe('strength');expect(lesson.original).toBe(source);expect(lesson.adapted).toBe(null);expect(lesson.why).toContain('assumption');expect(lesson.courseBullet).toBe('Explain the process step by step – show the logic');
});
it.each([
 ['Analytical','The rollout depends on completing the accessibility review.'],
 ['Amiable','I can help prepare the workshop notes.'],
 ['Driver','Please choose the preferred workshop date.'],
 ['Expressive','Imagine visitors exploring the workshop displays.'],
] as const)('examines adapted %s wording before falling back to practice',(style,quote)=>{
 const [lesson]=educationalLessons('Here is the workshop update.',quote,style);
 expect(lesson.type).toBe('strength');expect(lesson.original).toBe(null);expect(lesson.adapted).toBe(quote);expect(lesson.why).toContain('adapted wording');expect(lesson.note).not.toContain('introduced');expect(courseGuidance(style)).toContain(lesson.courseBullet);
});
it('attributes the skill to the original even when its wording changes',()=>{
 const a='The date depends on completing the review.',b='The schedule assumes that the review is complete.';
 const [lesson]=educationalLessons(a,b,'Analytical');expect(lesson.original).toBe(a);expect(lesson.adapted).toBe(null);expect(lesson.note).toContain('not an improvement');
});
it('does not endorse an adapted technique overlapping a preservation concern',()=>{
 const a='The proposal is pending.',b='I recommend approval because all reviews are complete.';
 const lessons=educationalLessons(a,b,'Analytical',[warning(a,b,'unsupportedAddition')]);
 expect(lessons.some(l=>l.type==='strength')).toBe(false);
});
it('uses general guidance only when neither current draft supports a technique',()=>{
 expect(educationalLessons('Here is the update.','The workshop is tomorrow.','Analytical')[0].type).toBe('practice');
 const a='The schedule depends on finishing the review';
 expect(educationalLessons(a,a,'Analytical')[0].original).toBe(a);
});
