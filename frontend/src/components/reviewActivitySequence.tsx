import {useState} from 'react';
import type {ReviewActivity} from '../services/reviewActivities';
export function ReviewActivitySequence({activities}:{activities:ReviewActivity[]}) {
 const [index,setIndex]=useState(0),[answers,setAnswers]=useState<Record<string,number>>({});
 const activity=activities[index];if(!activity)return null;
 const answer=answers[activity.id];
 return <section aria-label="Communication activities"><p>Activity {index+1} of {activities.length}</p><fieldset className="learningCheck"><legend>{activity.title}</legend>
 {activity.practice&&<p className="fieldHint">Practice exercise — alternatives are hypothetical, not quotations from your adapted response.</p>}
 <p>{activity.question}</p><blockquote>{activity.example}</blockquote>
 <div className="learningChoices">{activity.choices.map((choice,i)=><button type="button" className="button secondaryButton" key={choice} aria-pressed={answer===i} onClick={()=>setAnswers(state=>({...state,[activity.id]:i}))}>{choice}</button>)}</div>
 <p role="status" aria-live="polite">{answer===undefined?'Choose an answer to explore the implications.':activity.feedback[answer]}</p>
 {activity.courseBullet&&<p className="courseReference">Course connection: {activity.courseBullet}</p>}
 {answer!==undefined&&<p>For your next email: {activity.takeaway}</p>}
 </fieldset><nav aria-label="Activity navigation"><button type="button" className="button secondaryButton" disabled={index===0} onClick={()=>setIndex(i=>i-1)}>Previous</button>{' '}<button type="button" className="button secondaryButton" disabled={index===activities.length-1} onClick={()=>setIndex(i=>i+1)}>Continue</button></nav></section>;
}
