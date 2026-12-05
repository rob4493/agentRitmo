import type {Finding} from '../types/contracts';
import type {WritingStyle} from './readerState';
import type {ReviewActivity} from './reviewActivities';
import {reviewPresentation} from './reviewPresentation';
import {educationalEvidenceSupported} from './reviewComparison';
import {courseGuidance} from './courseGuidance';
export interface MeaningResolution {id:string;kind:'plan'|'estimate'|'proposal'|'condition';original:string;adapted:string;sourceSnapshot:string;outputSnapshot:string;why:string}
const count=(text:string,quote:string)=>quote?text.split(quote).length-1:0;
const condition=(text:string)=>text.match(/\b(?:only if|if|unless|provided that|subject to)\b[^.!?]*/i)?.[0]||'';
const numbers=(text:string)=>JSON.stringify((text.match(/\b\d+(?:[.,:]\d+)*\b/g)||[]).sort());
const sentences=(text:string)=>(text.match(/[.!?](?=\s+[A-Z]|$)/g)||[]).length;
// Eligibility is intentionally narrower than warning/teaching eligibility.
// A warning, matching words or a user quiz answer alone never authorizes a patch.
export function meaningResolutions(original:string,adapted:string,findings:Finding[]):MeaningResolution[] {
 const found:MeaningResolution[]=[];
 for(const group of reviewPresentation(findings,original,adapted).material) {
  const a=group.original,b=group.adapted;
  if(!a||!b||!group.records.every(r=>r.unique)||group.incoming||!educationalEvidenceSupported(original,adapted,a,b)||count(original,a)!==1||count(adapted,b)!==1)continue;
  if(/[\r\n]/.test(a+b)||sentences(a)>1||sentences(b)>1||a.length>400||b.length>400||numbers(a)!==numbers(b))continue;
  let kind:MeaningResolution['kind']|null=null;
  if(/\bestimated\b/i.test(a)&&(a.replace(/\bestimated\s+/i,'')===b||a.replace(/\bestimated\b/i,'confirmed')===b))kind='estimate';
  if(/\bproposed\b/i.test(a)&&a.replace(/\bproposed\b/i,'approved')===b)kind='proposal';
  const modal=a.match(/\b(?:can|could|may|might)\b(?!['’])(?=\s)(?!\s+(?:not|never|no)\b)/i);
  if(modal&&a.replace(modal[0],'will')===b)kind='proposal';
  const plan=a.match(/^I(?:['’]m| am) planning to (send|share) (.+)[.]$/i);
  if(plan) {
   const target=plan[1].toLowerCase()==='share'?/^I will share (.+)[.]$/i.exec(b):null;
   if(target&&(plan[2].replace(/\bafter\b/i,'right after')===target[1]||plan[2]===target[1]))kind='plan';
   // Complete report/date clauses only; never repair a partial heading/list.
   if(plan[1].toLowerCase()==='send'&&/^the final report on /i.test(plan[2])) {
    const date=plan[2].replace(/^the final report on /i,'');
    if(b===`The final report is scheduled for delivery on ${date}.`||b===`- Final report delivery date: ${date}`)kind='plan';
   }
  }
  // Allow only a bounded quote-offer rephrase. Additional clauses, changed
  // quantities/entities and generic lexical matches do not authorize restoring.
  const offer=a.match(/^I can send (?:you )?the complete quote (.+?) (if\b.+)[.]$/i);
  if(offer&&!condition(b)&&b===`I can send the complete quote ${offer[1]} for review.`)kind='condition';
  const trigger=condition(a);
  if(trigger&&!condition(b)&&a.replace(new RegExp('\\s+'+trigger.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'(?=[.!?]?$)'),'')===b)kind='condition';
  if(!kind)continue;
  const id=JSON.stringify([kind,a,b]);if(found.some(item=>item.id===id))continue;
  found.push({id,kind,original:a,adapted:b,sourceSnapshot:original,outputSnapshot:adapted,why:kind==='plan'?'A plan is not a confirmed delivery commitment.':kind==='estimate'?'An estimate is not an established amount.':kind==='condition'?'The condition determines when the action applies.':'A proposal or possibility is not a settled decision or commitment.'});
 }
 return found;
}
export function restoreMeaning(original:string,adapted:string,resolution:MeaningResolution):string|null {
 if(original!==resolution.sourceSnapshot||adapted!==resolution.outputSnapshot||count(original,resolution.original)!==1||count(adapted,resolution.adapted)!==1)return null;
 const next=adapted.replace(resolution.adapted,resolution.original);
 return next.length<=20000?next:null;
}
export function resolutionActivity(item:MeaningResolution,style:WritingStyle|null):ReviewActivity {
 return {id:'resolution:'+item.id,type:'intention',title:'Confirm your intention',question:'Should your response keep this original meaning?',choices:['Yes, keep my original meaning.','No, my intention has changed.','I am not sure yet.'],answer:null,feedback:[item.why+' You can explicitly restore the original passage below; this does not approve the response.','Write the changed intention in your original response, then revalidate. Selecting this answer does not authorize new facts or modify the response.','The intention remains unresolved. Review or edit the response before final approval.'],courseBullet:style?courseGuidance(style)[style==='Analytical'?3:style==='Amiable'?2:style==='Driver'?4:2]:null,takeaway:'Keep source intentions explicit; revalidate changes and review before approving.',example:'Original: '+item.original+'\nAdapted: '+item.adapted,practice:false,concernId:item.id};
}
export function withResolutionActivity(activities:ReviewActivity[],items:MeaningResolution[],style:WritingStyle|null) {
 if(!items.length)return activities;
 const first=resolutionActivity(items[0],style);
 // One focused intention interaction; other material concerns remain in Final
 // review. The next is offered after restoring/revalidating the current one.
 return [first,...activities.filter(a=>a.type!=='intention'&&a.type!=='difference')].slice(0,3);
}
export interface SourceIntention {source:string;passage:string}
export function sourceIntentionPending(intent:SourceIntention|null,source:string) {
 // Mechanical evidence of a relevant source edit, never proof of intent truth.
 if(!intent)return false;
 if(count(intent.source,intent.passage)!==1||source===intent.source||source.includes(intent.passage))return true;
 const at=intent.source.indexOf(intent.passage),prefix=intent.source.slice(0,at),suffix=intent.source.slice(at+intent.passage.length);
 if(!source.startsWith(prefix)||!source.endsWith(suffix))return true;
 const replacement=source.slice(prefix.length,suffix.length?source.length-suffix.length:source.length);
 return !/\p{L}/u.test(replacement);
}

export function hasUnresolvedMeaning(source:string,output:string,findings:Finding[],intent:SourceIntention|null=null) {
 return sourceIntentionPending(intent,source)||meaningResolutions(source,output,findings).length>0;
}
