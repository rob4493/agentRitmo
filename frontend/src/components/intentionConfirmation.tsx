// Legacy standalone exercise compatibility utility; current Review uses reviewActivities/ReviewActivitySequence.
import {useState} from 'react';
import type {IntentionQuestion} from '../services/intentionQuestions';
export function IntentionConfirmation({questions}:{questions:IntentionQuestion[]}) {
 const [index,setIndex]=useState(0);
 const [answers,setAnswers]=useState<Record<string,number>>({});
 const current=questions[index];if(!current)return null;
 const answer=answers[current.id];
 return <section aria-labelledby="intentionTitle"><h4 id="intentionTitle">Confirm your intention</h4>
  <fieldset className="learningCheck"><legend>{current.question}</legend>
   <blockquote>{current.original}</blockquote>
   <div className="learningChoices">{current.choices.map((choice,i)=><button type="button" className="button secondaryButton" key={choice} aria-pressed={answer===i} onClick={()=>setAnswers(values=>({...values,[current.id]:i}))}>{choice}</button>)}</div>
   <p role="status" aria-live="polite">{answer===undefined?'Choose what you intend; this does not change or approve your response.':current.feedback[answer]}</p>
  </fieldset>
  {questions.length>1&&<nav aria-label="Intention questions"><button type="button" className="button secondaryButton" disabled={index===0} onClick={()=>setIndex(value=>value-1)}>Previous concern</button>{' '}<button type="button" className="button secondaryButton" disabled={index===questions.length-1} onClick={()=>setIndex(value=>value+1)}>Next concern</button></nav>}
 </section>;
}
