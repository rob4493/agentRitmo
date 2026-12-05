import type {Finding} from '../types/contracts';
import type {WritingStyle} from './readerState';
import {courseGuidance} from './courseGuidance';
import {educationalComparisons,isGenericWordingFinding,educationalEvidenceSupported,educationalConcernKind,educationalConcernPriority} from './reviewComparison';

export interface EducationalLesson {
  type:'observed'|'strength'|'corrective'|'practice';
  title:string;
  original:string|null;
  adapted:string|null;
  courseBullet:string|null;
  why:string;
  apply:string;
  note:string;
}
interface Principle {title:string;bullet:number;why:string;apply:string}
const practice:Record<WritingStyle,Principle>={
  Expressive:{title:'Make your ideas engaging',bullet:2,why:'An energetic tone may help a reader engage with your ideas while their status stays clear.',apply:'Use active, inviting wording around the ideas already in your draft. Keep proposals as proposals and promises only where you intended them.'},
  Amiable:{title:'Use a considerate, cooperative tone',bullet:4,why:'A considerate tone may make your intended message easier to approach.',apply:'Acknowledge a concern or contribution you can genuinely support, then state the next step without adding a promise.'},
  Driver:{title:'Make the next step easy to find',bullet:4,why:'A clearly placed action or decision may help the reader see what you need.',apply:'Place your existing request or recommendation near the beginning. Keep estimates, approval requirements and conditions intact.'},
  Analytical:{title:'Organize what the reader needs',bullet:0,why:'A clear structure may help the reader distinguish known details from open questions.',apply:'Give distinct points their own paragraphs and keep supporting details near the statement they explain. Do not fill gaps with assumptions.'},
};
const commitmentCategories=new Set(['unsupportedCommitment','commitmentStrengthChanged','offerChangedToRequirement']);
const detailCategories=new Set(['numericalChange','quantityChanged','timingChanged','deadlineChange','decisionStatusChanged','statusChanged','uncertaintyChanged','qualificationChanged','unsupportedAddition','unsupportedAccomplishment','inventedPraise','incomingContextAddition','unsupportedExplanation']);

function correctivePrinciple(style:WritingStyle,finding:Finding):Principle|null {
  // Categories are pointers to potential concerns, not educational proof.
  const condition=(text:string)=>text.match(/\b(?:only if|if|unless|provided that|subject to)\b[^.!?]*/i)?.[0].toLowerCase().trim()||'';
  if(finding.category==='conditionChanged'||finding.category==='qualificationChanged') {
    const a=condition(finding.sourceEvidence),b=condition(finding.generatedText);
    if(a!==b&&(a||b))return {title:'Keep the intended condition',bullet:style==='Driver'?4:style==='Amiable'?2:style==='Analytical'?3:2,why:'The quoted action has a removed or differently worded condition; that may change when it applies.',apply:'Keep the original trigger unless you intend to change it.',};
    if(finding.category==='conditionChanged')return null;
  }
  if(commitmentCategories.has(finding.category)) {
    const strength=(text:string)=>text.match(/\b(?:can|could|may|might|will|shall|must|plan|planning|intend|required)\b/i)?.[0].toLowerCase()||'';
    if(strength(finding.sourceEvidence)===strength(finding.generatedText))return null;
  } else {
    if(!detailCategories.has(finding.category))return null;
    const qualifications=(text:string)=>[...text.matchAll(/\b(?:estimated?|expected?|expects|anticipated|approximate|preliminary|proposed|tentative|pending|confirmed|approved|unconfirmed|not|no|never)\b/gi)].map(item=>item[0].toLowerCase()).sort().join(' ');
    if(qualifications(finding.sourceEvidence)===qualifications(finding.generatedText))return null;
  }
  if(style==='Expressive')return {title:'Balance enthusiasm with accuracy',bullet:2,why:'Engaging language should preserve the facts, status and promises the writer supplied. These passages may differ in information that matters.',apply:'Retain the original facts, status and level of commitment, then add energy through wording or emphasis rather than making a proposed activity sound settled.'};
  if(style==='Amiable')return commitmentCategories.has(finding.category)?{title:'Be warm without adding promises',bullet:2,why:'Warmth should preserve what the writer is offering or promising. These passages may express different commitments or conditions.',apply:'Keep your original offer, promise and conditions. Add consideration through how you address the reader, not through a new obligation.'}:{title:'Show consideration without changing the facts',bullet:4,why:'A friendly reply still needs to preserve the information the writer supplied. These passages may differ in a detail that matters.',apply:'Use cooperative wording around the original facts and uncertainty. Do not add reassuring details that the writer has not supplied.'};
  if(style==='Driver')return commitmentCategories.has(finding.category)?{title:'Keep the intended commitment',bullet:4,why:'A clear next step should still distinguish a request, an offer and a promise. This wording may change what is expected.',apply:'State the existing action clearly while retaining its original conditions and strength. Do not turn an offer into an approval requirement.'}:{title:'Be direct without overstating certainty',bullet:6,why:'Direct writing should preserve the original details, including estimates, recommendations and decisions. These passages may differ in information that matters.',apply:'Say what is known plainly, while keeping the original facts and words that identify estimates, proposals and pending approval.'};
  return {title:commitmentCategories.has(finding.category)?'Make plans and conditions clear':'Be specific using supported details',bullet:commitmentCategories.has(finding.category)?3:1,why:'Specific writing is useful when it reflects the information the writer supplied. These passages may differ in a detail or condition that needs checking.',apply:'Keep the original facts, dates, uncertainty and commitments. Ask the writer about a missing detail rather than inventing a precise answer.'};
}
function positions(text:string,quote:string):number[] {
  const result:number[]=[];if(!quote)return result;
  for(let from=0;from<=text.length-quote.length;){const at=text.indexOf(quote,from);if(at<0)break;result.push(at);from=at+1;}
  return result;
}
function usablePair(original:string,adapted:string,a:string,b:string) {
  return a!==b&&a.length<=400&&b.length<=400&&(a.match(/\p{L}+/gu)||[]).length>=2&&(b.match(/\p{L}+/gu)||[]).length>=2&&positions(original,a).length===1&&positions(adapted,b).length===1;
}
function blocks(text:string) {
  let from=0;
  return text.split(/\r?\n[ \t]*\r?\n/).map(raw=>{const at=text.indexOf(raw,from);from=at+raw.length;const value=raw.trim();return value;}).filter(Boolean).slice(0,40);
}
function intersects(aStart:number,aEnd:number,starts:number[],length:number) {return starts.some(at=>at<aEnd&&aStart<at+length);}

export function practiceLesson(style:WritingStyle|null):EducationalLesson {
  if(!style)return {type:'practice',title:'Consider how your reader receives information',original:null,adapted:null,courseBullet:null,why:'This is general practice guidance, not an observation about the suggested response.',apply:'You can choose a reader style in Compose to explore its course guidance, or continue without a style. Keep your facts and intended commitments unchanged.',note:'No reader style is selected; no course-specific technique is being attributed.'};
  const item=practice[style];
  return {type:'practice',title:item.title,original:null,adapted:null,courseBullet:courseGuidance(style)[item.bullet],why:item.why,apply:item.apply,note:'General practice guidance — not an observation about this response.'};
}

// Lessons consume existing checks; they neither generate nor suppress warnings.
// A paired check is a potential concern, not proof of a meaning contradiction.
export function educationalLessons(original:string,adapted:string,style:WritingStyle|null,warnings:Finding[]=[],personalized=true):EducationalLesson[] {
  if(!style||!personalized)return [practiceLesson(style)];
  const lessons:EducationalLesson[]=[];
  const add=(lesson:EducationalLesson)=>{
    if(!lesson.courseBullet||!courseGuidance(style).includes(lesson.courseBullet))return;
    // Teach a skill once; warnings about separate occurrences remain intact in
    // Before you use this response, which has its own unchanged grouping rules.
    if(lessons.some(item=>item.type===lesson.type&&item.title===lesson.title&&item.courseBullet===lesson.courseBullet))return;
    lessons.push(lesson);
  };
  const material=warnings.filter(item=>!isGenericWordingFinding(item));
  const ranked=material.map((finding,index)=>({finding,index,kind:educationalConcernKind(finding,original,adapted)})).filter(item=>item.kind!=='retained'&&item.kind!=='uncertain'&&item.kind!=='conditionWording').sort((a,b)=>educationalConcernPriority(a.kind)-educationalConcernPriority(b.kind)||(a.finding.severity==='error'?0:1)-(b.finding.severity==='error'?0:1)||a.index-b.index);
  const observe=(a:string,b:string,title:string,bullet:number,why:string,apply:string)=>{
    if(!(a===b?positions(original,a).length===1&&positions(adapted,b).length===1&&a.length<=400:usablePair(original,adapted,a,b)))return;
    const start=original.indexOf(a),end=start+a.length,out=adapted.indexOf(b);
    const overlap=material.some(finding=>intersects(start,end,positions(original,finding.sourceEvidence),finding.sourceEvidence.length)||intersects(out,out+b.length,positions(adapted,finding.generatedText),finding.generatedText.length));
    // Presentation remains teachable alongside a preservation concern, with
    // an explicit limitation; it is never evidence of a successful adaptation.
    add({type:'observed',title,original:a,adapted:b,courseBullet:courseGuidance(style)[bullet],why,apply,note:overlap?'Presentation only: a concern affects this wording. Check it below before using the response.':'This describes presentation, not a check that the information is accurate or the response is ready to use.'});
  };
  // Style-relevant structures come first; matching names establish layout,
  // never preservation of their values, qualifications or responsibilities.
  if(style==='Driver'||style==='Analytical')for(const b of blocks(adapted)) {
    const lines=b.split(/\r?\n/).filter(line=>line.trim());
    if(lines.length<2||lines.length>6)continue;
    const labels=lines.map(line=>{
      const body=line.match(/^\s*[-*•]\s+(.+)$/)?.[1];
      if(!body)return '';
      return body.match(/^([^:;.!?]{1,60}):\s*\S/u)?.[1].trim()||body.match(/^(Option\s+[\p{L}\p{N}-]+)\b/iu)?.[1]||body.match(/^([\p{Lu}][\p{L}\p{N}'’-]*(?:\s+[\p{Lu}][\p{L}\p{N}'’-]*){0,3})(?=\s+\p{Ll})/u)?.[1]||'';
    });
    if(labels.some(label=>!label)||new Set(labels).size!==labels.length)continue;
    const hasLabel=(text:string,label:string)=>positions(text,label).filter(at=>!/[\p{L}\p{N}]/u.test(text[at-1]||' ')&&!/[\p{L}\p{N}]/u.test(text[at+label.length]||' ')).length===1;
    const candidates=blocks(original).filter(a=>{
      if(/^\s*[-*•]/m.test(a)||!labels.every(label=>hasLabel(a,label)))return false;
      const ordered=labels.map(label=>({label,at:a.indexOf(label)})).sort((x,y)=>x.at-y.at);
      return ordered.every((entry,index)=>{
        const detail=a.slice(entry.at+entry.label.length,ordered[index+1]?.at??a.length);
        return /\d/.test(detail)||(detail.match(/\b(?!and\b|or\b|with\b|the\b|is\b|are\b)[\p{L}]+\b/gu)||[]).length>=2;
      });
    });
    if(!candidates.length)continue;
    // Multiple source paragraphs can jointly establish the same named group.
    // Keep their contiguous source span rather than stitching quotations.
    const start=original.indexOf(candidates[0]),last=candidates[candidates.length-1];
    const span=original.slice(start,original.lastIndexOf(last)+last.length);
    const source=span.length<=400?span:candidates[0];
    observe(source,b,style==='Driver'?'Compare named alternatives clearly':'Group information by named alternative',style==='Driver'?2:0,'The same named alternatives now have separate list entries, which may make comparison easier. The list does not confirm their details.','Use a separate entry for each alternative; retain its qualifications.');
  }
  // Retained words plus a demonstrable order reversal support a local move,
  // even if unrelated passages were edited. A phrase alone proves no benefit.
  const sourceBlocks=blocks(original),outputBlocks=blocks(adapted);
  for(const [index,a] of sourceBlocks.entries()) {
    const at=outputBlocks.indexOf(a);
    if(at<0||at>=index||sourceBlocks.filter(text=>text===a).length!==1||outputBlocks.filter(text=>text===a).length!==1)continue;
    if(!sourceBlocks.slice(0,index).some(anchor=>sourceBlocks.filter(text=>text===anchor).length===1&&outputBlocks.filter(text=>text===anchor).length===1&&outputBlocks.indexOf(anchor)>at))continue;
    if(style==='Driver'&&/\b(?:I|we)\s+(?:recommend|suggest|propose)\b|\bplease\s+(?:approve|decide|choose|select|authorize)\b/i.test(a))observe(a,a,'Bring the existing recommendation forward',4,'The unchanged recommendation or decision request appears before an unchanged supporting passage.','Put the existing decision point where the reader can find it.');
    if(style==='Amiable'&&/\b(?:I|we)\s+(?:understand|appreciate)|\b(?:I|we)\s+(?:can|could|would be happy to|am happy to|are happy to)\s+(?:help|assist|support)\b/i.test(a))observe(a,a,'Bring existing consideration forward',4,'The unchanged acknowledgement or offer of help now appears before an unchanged supporting passage.','Make existing consideration easy to find without adding a promise.');
    if(style==='Expressive'&&/\b(?:our (?:vision|goal|aim)|we aim|imagine|picture|consider the possibilities)\b/i.test(a))observe(a,a,'Lead with the existing idea',3,'An unchanged framing idea now appears before an unchanged supporting passage.','Introduce the existing idea before its supporting details.');
  }
  for(const item of educationalComparisons(original,adapted,style,[],true)) {
    observe(item.original,item.adapted,item.technique,courseGuidance(style).indexOf(item.courseBullet),item.benefit,practice[style].apply);
  }
  // Exact word-sequence retention supports list organization, not new ideas,
  // enthusiasm, empathy or verified factual accuracy.
  if(style==='Analytical'||style==='Expressive')for(const b of outputBlocks) {
    const lines=b.split(/\r?\n/).filter(line=>line.trim());
    if(lines.length<2||!lines.every(line=>/^\s*[-*•]\s+/.test(line)))continue;
    const flattened=lines.map(line=>line.replace(/^\s*[-*•]\s+/,'')).join(' ').replace(/\s+/g,' ');
    const candidates=sourceBlocks.filter(a=>a.replace(/\s+/g,' ')===flattened);
    if(candidates.length===1)observe(candidates[0],b,style==='Analytical'?'Give existing points a clear structure':'Present existing ideas as separate items',style==='Analytical'?0:4,'The existing word sequence is presented as separate list items, which may make it easier to scan.','Use distinct entries without inventing ideas or changing their status.');
  }
  if(style==='Amiable') {
    const a=original.match(/\bThanks for\b/),b=adapted.match(/\bThank you for\b/);
    if(a&&b&&original.replace(a[0],'THANKS')===adapted.replace(b[0],'THANKS'))observe(original,adapted,'Express existing thanks explicitly',4,'The existing thanks is written as an explicit thank-you phrase, which may make appreciation clearer.','Express appreciation you can genuinely support, while keeping the rest of the message and its commitments intact.');
  }
  // Existing strengths need no rewrite. Require a unique, bounded source
  // sentence with an explicit communicative act; a cue is not semantic proof.
  // Never endorse a passage implicated by a current material concern.
  const strengths:Record<WritingStyle,{pattern:RegExp;title:string;bullet:number;why:string;apply:string}>={
    Analytical:{pattern:/\b(?:because|based on)\s+\S|\b(?:assumes?|depends? on|is conditional on|is contingent on)\s+(?:that\s+)?\S/i,title:'Connect a conclusion to its reasoning',bullet:5,why:'Your original wording makes a reason, assumption or dependency explicit. A reader who prefers Analytical communication may find that connection useful when evaluating your conclusion.',apply:'In your next email, place the relevant reason beside the conclusion it supports.'},
    Amiable:{pattern:/\b(?:I|we) (?:appreciate|understand)\b|\b(?:I|we) (?:can|could) (?:help|assist|support)\b|\b(?:raised|reported|mentioned|shared)\b[^.!?]{0,100}\b(?:concerns|difficult|challenges)\b/i,title:'Make consideration explicit',bullet:4,why:'Your original wording acknowledges a concern or contribution, or offers help. That can make a reply more approachable for someone who prefers Amiable communication.',apply:'Next time, acknowledge a specific contribution or offer help you actually intend to give.'},
    Driver:{pattern:/\b(?:I|we) recommend\b|\bplease (?:approve|decide|choose|select)\b/i,title:'Make the decision point easy to find',bullet:4,why:'Your original wording states a recommendation or decision request explicitly. A reader who prefers Driver communication may find it easier to identify the next decision.',apply:'In your next email, state the decision you need, then give the details that support it.'},
    Expressive:{pattern:/\b(?:our vision|our goal|our aim|we aim|imagine|picture)\b/i,title:'Give the reader a picture of the idea',bullet:3,why:'Your original wording offers a framing idea. For someone who prefers Expressive communication, that may provide an inviting entry point into the details.',apply:'Next time, introduce the idea you want the reader to picture before explaining its details.'},
  };
  const strength=strengths[style];
  // Examine each draft independently. Original-first attribution avoids claiming
  // a technique was introduced by adaptation when the writer already used it.
  // No cross-draft equivalence or semantic preservation is inferred here.
  for(const [origin,text] of [['original',original],['adapted',adapted]] as const) {
    for(const match of text.matchAll(/[^.!?\n]+(?:[.!?](?=\s|$)|$)/g)) {
      const quote=match[0].trim();
      if(style==='Amiable'&&/\b(?:nobody|no one|no|not|never)\b/i.test(quote))continue;
      if(quote.length>280||(quote.match(/\p{L}+/gu)||[]).length<4||!strength.pattern.test(quote)||positions(text,quote).length!==1)continue;
      const start=text.indexOf(quote);
      const affected=material.some(f=>{
        const source=positions(original,f.sourceEvidence),output=positions(adapted,f.generatedText);
        return (!source.length&&!output.length)||intersects(start,start+quote.length,origin==='original'?source:output,origin==='original'?f.sourceEvidence.length:f.generatedText.length);
      });
      if(affected)continue;
      add({type:'strength',title:strength.title,original:origin==='original'?quote:null,adapted:origin==='adapted'?quote:null,courseBullet:courseGuidance(style)[strength.bullet],why:origin==='original'?strength.why:strength.why.replace('Your original wording','Your adapted wording'),apply:strength.apply,note:origin==='original'?'An existing technique in your original, not an improvement introduced by Ritmo.':'An observable technique in the adapted response, not proof of improved meaning or overall style fit.'});
      break;
    }
    if(lessons.some(lesson=>lesson.type==='strength'))break;
  }
  for(const {finding,kind} of ranked) {
    const a=finding.sourceEvidence,b=finding.generatedText;
    const principle=correctivePrinciple(style,kind==='commitment'?{...finding,category:'commitmentStrengthChanged'}:finding);
    if(!principle||!usablePair(original,adapted,a,b)||!educationalEvidenceSupported(original,adapted,a,b))continue;
    add({type:'corrective',title:principle.title,original:a,adapted:b,courseBullet:courseGuidance(style)[principle.bullet],why:principle.why,apply:principle.apply,note:'A potential concern, not praise for the adaptation. Check the information below before using the response.'});
  }
  // Prioritize grounded condition/commitment concerns, then retained structure
  // and other supported teaching. This ranks educational relevance, not
  // preservation accuracy, warning severity or communication-style confidence.
  const retained=(lesson:EducationalLesson)=>lesson.original!==null&&lesson.adapted!==null&&lesson.original.replace(/(^|\n)\s*[-*•]\s+/g,'$1').replace(/\s+/g,' ')===lesson.adapted.replace(/(^|\n)\s*[-*•]\s+/g,'$1').replace(/\s+/g,' ');
  const lessonRank=(lesson:EducationalLesson)=>lesson.type==='corrective'&&ranked.some(item=>educationalConcernPriority(item.kind)===0&&item.finding.sourceEvidence===lesson.original&&item.finding.generatedText===lesson.adapted)?-1:lesson.type==='observed'?0:lesson.type==='corrective'?1:2;
  lessons.sort((a,b)=>lessonRank(a)-lessonRank(b)||(a.type==='observed'&&b.type==='observed'?Number(retained(b))-Number(retained(a)):0));
  return lessons.length?lessons.slice(0,2):[practiceLesson(style)];
}


export function lessonExplanation(lesson:EducationalLesson):string {
  if(lesson.type==='strength')return lesson.why;
  if(lesson.type==='practice')return 'As general practice, not an observation about this response: '+lesson.why;
  if(lesson.type==='corrective')return lesson.title==='Keep the intended condition'
    ?'This change may need care. A clear condition helps your reader understand when an action applies. The two excerpts use different triggers; clarity comes from expressing the intended trigger, not replacing it.'
    :'This change may need care. '+lesson.why;
  if(/comparison|alternatives|named alternative/i.test(lesson.title))return 'Separate entries give each alternative a clear place. Readers who prefer direct decisions or structured information may find it easier to compare choices without searching through a paragraph.';
  if(/paragraph|structure|separate items/i.test(lesson.title))return 'Separating related points may make it easier for a reader who values structure to follow each idea. The example shows organization of existing wording, rather than additional information.';
  if(/thanks|thank-you/i.test(lesson.title))return 'Both drafts express appreciation. The adapted phrase spells it out more fully; this is a wording choice, not new empathy or a new offer of help.';
  if(/consideration|acknowledgement/i.test(lesson.title))return 'Leading with your existing acknowledgement lets the reader encounter your consideration before the details. This may suit someone who prefers a warm, cooperative approach.';
  if(/recommendation|decision request/i.test(lesson.title))return 'Placing the existing decision point earlier may help a reader who prefers direct communication find what you need before reading the supporting details.';
  if(/idea|big picture/i.test(lesson.title))return 'Beginning with the existing framing idea may help a reader see the bigger picture before the details. The idea was already yours; its position has changed.';
  return lesson.why;
}
