import {educationalEvidenceSupported} from './reviewComparison';
import type {EducationalLesson} from './educationalLessons';
import type {WritingStyle} from './readerState';
import type {ReviewConcern} from './reviewPresentation';
import {intentionQuestions} from './intentionQuestions';
import {courseGuidance} from './courseGuidance';
export interface ReviewActivity {id:string;type:'wording'|'difference'|'organization'|'intention';title:string;question:string;choices:string[];answer:number|null;feedback:string[];courseBullet:string|null;takeaway:string;example:string;practice:boolean;concernId?:string}
export function reviewActivities(original:string,adapted:string,style:WritingStyle|null,lesson:EducationalLesson,groups:ReviewConcern[]):ReviewActivity[] {
 const activities:ReviewActivity[]=[];
 const bullet=lesson.courseBullet;
 const add=(a:ReviewActivity)=>{if(activities.length<3)activities.push(a);};
 // Only a single bounded modal replacement establishes the quiz distinction.
 // Other detector interpretations are questions about intent, never answer keys.
 for(const g of groups) {
  if(g.purpose!=='material'||!g.original||!g.adapted||!original.includes(g.original)||!adapted.includes(g.adapted)||!g.records.every(r=>r.unique)||g.incoming)continue;
  const a=g.original,b=g.adapted;
  if(!educationalEvidenceSupported(original,adapted,a,b))continue;
  const modal=a.match(/\b(can|may|might|could)\b(?!['’])(?=\s)(?!\s+(?:not|never|no)\b)/i);
  const estimate=a.match(/\bestimated \b/i);
  let distinction='';
  if(modal&&a.replace(modal[0],'will')===b)distinction='A possibility or offer is expressed as a definite commitment';
  else if(estimate&&a.replace(estimate[0],'')===b)distinction='The estimate qualification has been removed';
  const number=a.match(/\b\d+(?:\.\d+)?\b/),changedNumber=b.match(/\b\d+(?:\.\d+)?\b/);
  if(!distinction&&number&&changedNumber&&number[0]!==changedNumber[0]&&a.replace(number[0],changedNumber[0])===b)distinction='The stated numerical value changed';
  if(!distinction&&/\bpending\b/.test(a)&&a.replace(/\bpending\b/,'granted')===b)distinction='Pending approval is now described as granted';
  if(!distinction)continue;
  add({id:'difference:'+g.id,type:'difference',title:'Spot the difference',question:'What changed between these exact passages?',choices:[distinction,'Only the paragraph layout changed',"I'm not sure"],answer:0,feedback:[distinction+'. Decide whether that stronger wording is intended; if not, edit and revalidate.',distinction+'. This affects how the statement may be understood, not just its layout.','Compare the qualification in the original with the adapted wording. '+distinction+'.'],courseBullet:style?courseGuidance(style)[style==='Amiable'?2:style==='Analytical'?3:style==='Driver'?6:2]:null,takeaway:'Choose words that express the strength of the information you intend to communicate.',example:`Original: ${a}\nAdapted: ${b}`,practice:false,concernId:g.id});break;
 }
 for(const q of intentionQuestions(groups,original,adapted)) {
  if(activities.some(a=>a.concernId===q.id))continue;
  if(activities.some(a=>a.type==='intention'))break;
  add({id:'intention:'+q.id,type:'intention',title:'Confirm your intention',question:q.question,choices:q.choices,answer:null,feedback:q.feedback,courseBullet:bullet,takeaway:'If your intention differs from the original, edit and revalidate before final approval.',example:q.original,practice:false,concernId:q.id});
 }
 // Alternatives are explicitly hypothetical; neither is attributed to an actual
 // draft. A minimal modal contrast teaches tone without claiming style accuracy.
 // A word boundary also occurs before an apostrophe: it does not exclude can't.
 // Require a separate affirmative continuation; uncertain/negative forms use
 // the existing general practice fallback without rewriting their meaning.
 const offer=original.match(/[^.!?\n]*\bI can\b(?!['’])(?=\s)(?!\s+(?:not|never|no)\b)[^.!?\n]*[.!?]/)?.[0].trim();
 if(style&&offer&&offer.length<260&&!activities.some(a=>a.type==='difference'))add({id:'wording',type:'wording',title:'Choose the better wording',question:`Which practice alternative keeps the original offer while using ${style==='Amiable'?'a warm, cooperative tone':style==='Analytical'?'precise wording about the offer':style==='Driver'?'a clear offer without a stronger promise':'inviting wording without a stronger promise'}?`,choices:[offer.replace(/\bI can\b/,'I will'),offer.replace(/\bI can\b/,"I'd be happy to")],answer:1,feedback:['“I will” presents a commitment. If you intend an offer, keep that distinction explicit.','Willingness can be expressed politely without turning the offer into a definite promise.'],courseBullet:style==='Amiable'?courseGuidance(style)[4]:bullet,takeaway:'Adapt tone while retaining the intended offer and its conditions.',example:'Original: '+offer,practice:true});
 const source=(original.match(/[^.!?\n]+(?:[.!?](?=\s|$)|$)/g)||[]).map(s=>s.trim()).filter(s=>s.length>10&&s.length<280&&!/^(?:Subject:|Hi\b|Hello\b|Dear\b|Thanks[,!]?)/i.test(s));
 const preferred=lesson.original;
 const other=source.find(s=>s!==preferred&&!s.includes(preferred||'\u0000'));
 if(style&&preferred&&other&&(lesson.type==='strength'||lesson.type==='observed')&&/reasoning|recommendation|decision|consideration|acknowledgement|idea|big picture/.test(lesson.title))add({id:'organization',type:'organization',title:'Organize your message',question:'Which passage would you foreground to apply this lesson for your reader?',choices:[other,preferred],answer:1,feedback:['This passage may still be useful. The other passage directly illustrates the skill in this lesson.','This passage directly illustrates the skill in the lesson. Its placement may help the reader find that information sooner; it does not verify the facts.'],courseBullet:bullet,takeaway:lesson.apply,example:'Exact passages from your original response.',practice:false});
 // Fill available slots with distinct, explicitly general course practice.
 // Do not invent more draft-specific evidence just to reach three activities.
 if(style&&!activities.some(a=>a.type==='organization')) {
  const focus=style==='Analytical'?'Group related facts with the conclusion they support':style==='Amiable'?'Acknowledge the concern before explaining the next step':style==='Driver'?'Put the decision request before supporting details':'Introduce the big picture before its details';
  add({id:'organizationPractice',type:'organization',title:'Organize your message',question:'Which organization would you try for this reader?',choices:[focus,'Present all points in one undifferentiated paragraph'],answer:0,feedback:[focus+'. This may make the message easier to follow; preserve the original facts and conditions.','Distinct points are easier to locate when their relationship is clear. '+focus+'.'],courseBullet:courseGuidance(style)[style==='Analytical'?0:style==='Amiable'?4:style==='Driver'?4:3],takeaway:'Choose an order that helps the reader find the purpose and supporting information.',example:'General course practice, not a finding about your response.',practice:true});
 }
 if(style&&activities.length<3) {
  const item=style==='Analytical'?{bullet:4,question:'How should you support a claim?',right:'Use relevant evidence and identify what remains unknown.',wrong:'Fill missing details with plausible assumptions.',feedback:'Evidence helps the reader evaluate a claim. Plausibility alone does not establish a fact.'}:style==='Amiable'?{bullet:5,question:'Which approach shows empathy without inventing reassurance?',right:'Acknowledge the concern without assuming how everyone feels.',wrong:'Promise that everyone will be satisfied.',feedback:'Acknowledging a concern can show consideration without claiming to know another person’s feelings or the outcome.'}:style==='Driver'?{bullet:1,question:'What belongs in a concise decision message?',right:'Necessary decision details, including material qualifications.',wrong:'Only the recommendation, omitting relevant limitations.',feedback:'Concise writing removes clutter, not information the reader needs to make a sound decision.'}:{bullet:0,question:'How can you recognize an achievement responsibly?',right:'Recognize a specific achievement supported by the information you have.',wrong:'Invent an accomplishment to make the message more inspiring.',feedback:'Specific, supported recognition can make a message engaging without adding an accomplishment that did not occur.'};
  add({id:'coursePractice',type:'wording',title:'Apply the course guidance',question:item.question,choices:[item.wrong,item.right],answer:1,feedback:[item.feedback,item.feedback],courseBullet:courseGuidance(style)[item.bullet],takeaway:item.right,example:'General course practice, not a quotation or assessment of your response.',practice:true});
 }
 // A supported personal lesson can anchor one distinct general intention
 // exercise; do not manufacture a source-specific example to fill the sequence.
 if(style&&activities.length<3&&(lesson.type==='strength'||lesson.type==='observed'))add({id:'intentionPractice',type:'wording',title:'Keep your intention clear',question:'Which approach keeps the sender’s intention clear while adapting the tone?',choices:['Keep the original offer and its conditions explicit','Make every action sound definite to strengthen the tone'],answer:0,feedback:['Tone can change without strengthening an offer or removing its conditions. Keep only commitments you intend to make.','A stronger tone must not turn an offer into a promise. Keep the original offer and its conditions explicit.'],courseBullet:courseGuidance(style)[style==='Amiable'?2:style==='Analytical'?3:style==='Driver'?4:2],takeaway:'Choose wording that preserves what you intend to offer or commit to.',example:'General communication practice, not a finding about your response.',practice:true});
 if(!activities.length)add({id:'practice',type:'organization',title:'Organize your message',question:style?`Which focus may help a reader who prefers ${style} communication?`:'Which focus helps preserve your intended meaning?',choices:[style==='Analytical'?'Place relevant reasoning beside the conclusion':style==='Amiable'?'Acknowledge people’s concerns with considerate wording':style==='Driver'?'Place the existing decision point early':style==='Expressive'?'Introduce the big picture before its details':'Keep facts and intended commitments clear','Make the message sound certain even when the source is tentative'],answer:0,feedback:['This is a presentation choice; keep the underlying facts and qualifications intact.','Greater certainty is not a substitute for reader-oriented organization. Preserve the source’s qualifications.'],courseBullet:bullet,takeaway:lesson.apply,example:'General communication practice; no draft-specific conclusion is being asserted.',practice:true});
 return activities;
}
