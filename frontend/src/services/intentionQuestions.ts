import {educationalEvidenceSupported,educationalConcernKind,educationalConcernPriority} from './reviewComparison';
import type {ReviewConcern} from './reviewPresentation';
export interface IntentionQuestion {id:string;question:string;original:string;adapted:string;choices:string[];feedback:string[]}
// Consume existing grounded groups only; do not infer new preservation defects.
export function intentionQuestions(groups:ReviewConcern[],original:string,adapted:string):IntentionQuestion[] {
 const priority=['action','approval','estimate','expectation','status','sender','recipient','numbers','timing'];
 return groups.filter(g=>g.purpose==='material'&&g.original&&original.includes(g.original)&&(!g.adapted||adapted.includes(g.adapted))&&g.records.every(r=>r.unique)&&!g.incoming&&(!g.adapted||educationalEvidenceSupported(original,adapted,g.original,g.adapted))&&g.records.some(r=>!['retained','uncertain'].includes(educationalConcernKind(r.finding,original,adapted))))
 .sort((a,b)=>{const rank=(g:ReviewConcern)=>{const i=priority.indexOf(g.records[0].topic);return i<0?priority.length:i;};const importance=(g:ReviewConcern)=>Math.min(...g.records.map(r=>educationalConcernPriority(educationalConcernKind(r.finding,original,adapted))));return importance(a)-importance(b)||rank(a)-rank(b);})
 .map(g=>{
  const rawTopic=g.records[0].topic;
  const topic=rawTopic==='estimate'&&!/\bestimat(?:e|ed)\b/i.test(g.original)||rawTopic==='expectation'&&!/\bexpect(?:ed|s)?\b/i.test(g.original)?'other':rawTopic;
  const condition=g.original.match(/\b(?:only if|if|unless|provided that|subject to)\b[^.!?]*/i)?.[0];
  const keep='Keep this intention explicit in the response. If the adapted wording does not express it, edit and revalidate before final approval.';
  const change='This differs from the original intention. Edit the response to state what you now intend, then revalidate. This answer does not authorize new facts or approve the response.';
  const unsure='Your intention remains unresolved. Clarify it before final approval; this answer does not establish which wording is correct.';
  const question=topic==='action'&&condition?`Should this original condition still apply: “${condition}”?`:topic==='estimate'?'Should this cost still be presented as an estimate?':topic==='expectation'?'Should this timing remain expected rather than definite?':topic==='approval'?'Which approval wording reflects what you intend to communicate?':topic==='sender'||topic==='recipient'?'Which identity wording do you intend to keep?':'Which wording reflects the information or commitment you intend to communicate?';
  const choices=topic==='action'&&condition?['Yes, retain this condition.','No, I intend a different condition or no condition.',"I'm not sure yet."]:topic==='estimate'?['Keep the cost qualified as an estimate.','I intend to state a definite cost.',"I'm not sure yet."]:topic==='expectation'?['Keep the timeline qualified as expected.','I intend to state a definite timeline.',"I'm not sure yet."]:[`Keep the original: “${g.original}”`,g.adapted?`Use the adapted wording: “${g.adapted}”`:'I intend to omit this wording.',"I'm not sure yet."];
  return {id:g.id,question,original:g.original,adapted:g.adapted,choices,feedback:[keep,change,unsure]};
 });
}
