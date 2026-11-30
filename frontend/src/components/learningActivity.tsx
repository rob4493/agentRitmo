// Legacy single-exercise renderer retained for compatibility tests only.
// Normal Review uses ReviewActivitySequence.
import {useState} from 'react';
import type {LearningCheck} from '../services/learningCheck';

export function LearningActivity({activity}:{activity:LearningCheck}) {
  const [answer,setAnswer]=useState<number|null>(null);
  return <fieldset className="learningCheck"><legend>{activity.general?'General communication exercise':'Quick learning check'}</legend><p>{activity.question}</p>
    <div className="learningChoices">{activity.choices.map((choice,index)=><button type="button" className="button secondaryButton" key={choice} aria-pressed={answer===index} onClick={()=>setAnswer(index)}>{choice}</button>)}</div>
    <p role="status" aria-live="polite">{answer===null?'Choose an answer for feedback.':(answer===activity.answer?'Yes. ':'Consider this: ')+activity.feedback}</p>
  </fieldset>;
}
