import {meaningResolutions,withResolutionActivity,type MeaningResolution} from '../services/meaningResolution';
import type {ReactNode} from 'react';
import type {ImprovementResult,ValidationResult} from '../types/contracts';
import type {WritingStyle} from '../services/readerState';
import {communicationStyles,StyleGlyph} from './discoverScreen';
import {reviewActivities} from '../services/reviewActivities';
import {ReviewActivitySequence} from './reviewActivitySequence';
import {reviewPresentation,uncertainTopics} from '../services/reviewPresentation';
import {type EducationalLesson,educationalLessons,lessonExplanation} from '../services/educationalLessons';

function ShortQuotation({text,limit=180}:{text:string;limit?:number}) {
  const chars=Array.from(text);
  return text?<div><blockquote>{chars.slice(0,limit).join('')}</blockquote>{chars.length>limit&&<span aria-label="quotation continues">…</span>}</div>:<p className="fieldHint">No wording in this part.</p>;
}

function Lesson({lesson}:{lesson:EducationalLesson}) {
  const example=lesson.type==='strength'?lesson.original??lesson.adapted:lesson.type==='corrective'?lesson.original:lesson.adapted;
  return <article className="observedComparison"><h4>{lesson.title}</h4>
    <p>{lessonExplanation(lesson).replace('The two excerpts use different triggers; clarity comes from expressing the intended trigger, not replacing it.','Use the intended trigger rather than replacing it with a different one.')}</p>
    {example&&<div><span className="evidenceLabel">{lesson.original===example?(lesson.type==='corrective'?'From your original response: ':'Already in your original: '):'In your adapted response: '}</span><ShortQuotation text={example}/></div>}
    {lesson.courseBullet&&<p className="courseReference"><span className="evidenceLabel">Course connection: </span>{lesson.courseBullet}</p>}

    <p className="coachingTakeaway"><span className="evidenceLabel">For your next email: </span>{lesson.apply}</p>
    {lesson.type==='observed'&&lesson.note.startsWith('Presentation only')&&<p className="fieldHint">Presentation only: a concern affects this wording. See Final review.</p>}
  </article>;
}
export function IntegratedReview({originalDraft,improvedDraft,validation,result,preservationWarnings,actions,targetStyle=null,receivedEmail='',reviewRevision=0,onRestoreMeaning,onIntentionChoice,onEditSource,resolutionBusy=false,intentionNeedsSource=false}:{originalDraft:string;improvedDraft:string;validation:ValidationResult|null;result:ImprovementResult;preservationWarnings:string[];actions:ReactNode;targetStyle?:WritingStyle|null;receivedEmail?:string;reviewRevision?:number;onRestoreMeaning?:(item:MeaningResolution)=>void;onIntentionChoice?:(passage:string,choice:number)=>void;onEditSource?:()=>void;resolutionBusy?:boolean;intentionNeedsSource?:boolean}) {
  const guidance=communicationStyles.find(style=>style.name===targetStyle);
  const lessons=educationalLessons(originalDraft,improvedDraft,targetStyle,validation?.findings||[],Boolean(validation)&&!result.isMock);
  const presentation=reviewPresentation(validation?.findings||[],originalDraft,improvedDraft,receivedEmail);
  // Consolidate repeated advice only at presentation level. Each independent
  // evidence pair remains represented; no detector record is removed or merged.
  const finalSummary=new Map<string,{title:string;instruction:string;examples:Map<string,{original:string;adapted:string}>}>();
  for(const group of presentation.material){
    const key=JSON.stringify([group.title,group.instruction]);
    const item=finalSummary.get(key)||{title:group.title,instruction:group.instruction,examples:new Map()};
    item.examples.set(JSON.stringify([group.original,group.adapted]),{original:group.original,adapted:group.adapted});finalSummary.set(key,item);
  }
  const resolutions=validation&&!result.isMock?meaningResolutions(originalDraft,improvedDraft,validation.findings):[];
  const activities=withResolutionActivity(reviewActivities(originalDraft,improvedDraft,targetStyle,lessons[0],validation&&!result.isMock?presentation.material:[]),resolutions,targetStyle);
  // The API repeats finding explanations in preservationWarnings. Render each concern once;
  // Full structured findings remain in validation/API data for developer inspection;
  // the normal Review never renders raw technical diagnostics.
  const repeated=new Set((validation?.findings||[]).map(item=>item.explanation));
  const extraWarnings=[...new Set(preservationWarnings)].filter(text=>!repeated.has(text)&&text!=='Human review required: limited deterministic checks do not verify semantic preservation or style accuracy. Verify names, facts, questions, conditions and commitments before approving.');
  return <section className={`integratedReview educationalReview compactReview ${guidance?`style${guidance.name}`:''}`} id="integratedReview" aria-labelledby="integratedReviewTitle">
    <h2 id="integratedReviewTitle">Review your response</h2>
    <section className="learningSection" aria-labelledby="learnedTitle"><div className="coachingHeading">{targetStyle&&<span className="coachingIcon"><StyleGlyph name={targetStyle}/></span>}<div>{targetStyle&&<p className="coachingStyle">{targetStyle} communication</p>}<h3 id="learnedTitle">What you learned</h3></div></div>
      {!validation&&<p>You edited the response. Revalidate to refresh personalized lessons.</p>}
      {originalDraft===improvedDraft&&validation&&<p>Your original wording was retained. It may already suit your reader; style fit still needs your review.</p>}
      {lessons[0]&&<Lesson key={JSON.stringify([originalDraft,improvedDraft,targetStyle,validation,result.isMock])} lesson={lessons[0]}/>}
      <ReviewActivitySequence key={JSON.stringify([reviewRevision,originalDraft,improvedDraft,receivedEmail,targetStyle,validation,result])} activities={activities} resolutions={resolutions} onRestore={onRestoreMeaning} disabled={resolutionBusy} onEditSource={onEditSource} onIntentionChoice={(activity,choice)=>{const item=resolutions.find(r=>r.id===activity.concernId);const passage=item?.original||activity.example;if(originalDraft.includes(passage))onIntentionChoice?.(passage,choice);}}/>
      {result.isMock&&<p className="fieldHint">Spacing demonstration only; no AI style adaptation was performed.</p>}
    </section>
    <section className="learningSection" aria-labelledby="preservationTitle"><h3 id="preservationTitle">Final review</h3>{resolutions.length>0&&<p role="status">Resolve {resolutions.length} identified meaning {resolutions.length===1?'change':'changes'} before approval. Restore the source wording or edit and revalidate; answering alone does not resolve a change.</p>}{intentionNeedsSource&&<p role="status">Write the changed intention in the corresponding original passage before revalidating. Keep surrounding source text unchanged during this resolution.</p>}{!validation?<p role="status">Previous checks and approval are invalid. Revalidate before approving.</p>:<>
      {presentation.material.length>0&&<ul className="finalConcerns">{[...finalSummary.entries()].map(([key,group])=><li key={key}><strong>{group.title}.</strong> {group.instruction}{group.examples.size>1&&<details><summary>Review {group.examples.size} affected passages</summary>{[...group.examples.entries()].map(([id,example])=><p key={id}>Original: <q>{example.original}</q>{example.adapted&&<> · Adapted: <q>{example.adapted}</q></>}</p>)}</details>}</li>)}</ul>}
      {presentation.uncertain.length>0&&<p>Some checks could not reliably associate {uncertainTopics(presentation.uncertain)}. Review these aspects of the full response; this does not establish an error.</p>}
      {!presentation.material.length&&!presentation.uncertain.length&&<p>No targeted material concern was identified. Review the full response; automated checks can miss meaning changes.</p>}
      {extraWarnings.length>0&&<p>Additional review notes remain unresolved. Review facts, identities and intended commitments in the full response before approving.</p>}
      <p className="fieldHint">The learning check does not verify accuracy. Your review and explicit approval are still required.</p>
    </>}</section>
    {actions}
  </section>;
}
