import {it,expect} from 'vitest';
import {reviewPresentation} from './reviewPresentation';
import {intentionQuestions} from './intentionQuestions';
import type {Finding} from '../types/contracts';
function questions(original:string,adapted:string,category='conditionChanged') {
 const finding:Finding={category,sourceEvidence:original,generatedText:adapted,severity:'warning',reviewMethod:'deterministic',explanation:'Potential material difference',suggestedAction:'Review'};
 return intentionQuestions(reviewPresentation([finding],original,adapted).material,original,adapted);
}
it('grounds a condition question in the exact user clause and explains each intention',()=>{
 const a='I can organize a separate discussion with the affected employees if management agrees.',b='I will organize a separate discussion with the affected employees.';
 const [q]=questions(a,b);expect(q.question).toContain('if management agrees');expect(q.original).toBe(a);expect(q.choices).toHaveLength(3);expect(q.choices[2]).toContain('not sure');expect(q.feedback[0]).toContain('edit and revalidate');expect(q.feedback[1]).toContain('differs from the original');expect(q.feedback[2]).toContain('unresolved');
});
it.each([
 ['Analytical','The estimated price is $80.','The price is $80.','qualificationChanged','estimate'],
 ['Amiable','I can help if you need support.','I will help.','conditionChanged','condition'],
 ['Driver','Approval is pending.','Approval is granted.','decisionStatusChanged','approval'],
 ['Expressive','Our proposed launch is expected in May.','Our launch is in May.','uncertaintyChanged','expected'],
])('supports %s concerns without style-specific detector rules',(style,a,b,category,word)=>{
 const [q]=questions(a,b,category);expect(q.question.toLowerCase()).toContain(word);expect(q.original).toBe(a);expect(q.adapted).toBe(b);expect(q.feedback[1]).toContain('revalidate');expect(q.feedback[2]).toContain('unresolved');
});
it('never promotes an uncertain or unlocated comparison to a confirmation',()=>{

 const groups=reviewPresentation([{category:'numericalChange',sourceEvidence:'missing',generatedText:'Actual output.',severity:'warning',reviewMethod:'deterministic',explanation:'Associations are ambiguous',suggestedAction:'Review'}],'Actual source.','Actual output.');
 expect(intentionQuestions(groups.uncertain,'Actual source.','Actual output.')).toEqual([]);
 expect(intentionQuestions(groups.material,'Actual source.','Actual output.')).toEqual([]);

});
it('does not assume estimate status originates in the original when only output is estimated',()=>{
 const [q]=questions('The price is $80.','The estimated price is $80.','qualificationChanged');
 expect(q.question).not.toContain('still');expect(q.choices[0]).toContain('The price is $80.');
});
