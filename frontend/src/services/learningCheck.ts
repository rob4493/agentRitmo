// Legacy standalone exercise compatibility utility; current Review uses reviewActivities/ReviewActivitySequence.
import type {EducationalLesson} from './educationalLessons';
import type {WritingStyle} from './readerState';

export interface LearningCheck {general:boolean;question:string;choices:string[];answer:number;feedback:string}
// Educational recognition only. No warning is promoted to a confirmed error,
// and answering never updates validation, draft state or approval.
export function learningCheck(lesson:EducationalLesson,style:WritingStyle|null):LearningCheck {
  const personal=lesson.type==='observed'||lesson.type==='strength';
  const quote=lesson.original??lesson.adapted;
  if(personal&&quote) {
    const skill=/reasoning/.test(lesson.title)?['Making a reason or dependency explicit','Presenting the statement without its supporting context','The example explicitly connects a statement with a reason, assumption or dependency. That connection helps a reader evaluate it; it does not prove the reasoning is correct.']:
      /alternatives|named alternative|paragraph|structure|separate items/.test(lesson.title)?['Organizing information so related points are easier to find','Adding new facts to make the message more convincing','The example illustrates organization of information. Layout may help a reader compare or follow points, but does not establish that the facts are correct.']:
      /consideration|acknowledgement|thanks|thank-you/.test(lesson.title)?['Expressing consideration or appreciation','Making a stronger promise to the reader','Acknowledgement or appreciation can make the message more approachable without requiring a new promise.']:
      /decision|recommendation/.test(lesson.title)?['Making a recommendation or decision request easier to identify','Making the decision on the reader’s behalf','A clear recommendation or request helps the reader see the decision point. It does not itself grant approval.']:
      /idea|big picture/.test(lesson.title)?['Giving the reader a framing idea','Confirming that the idea has already been completed','A framing idea introduces what the writer wants the reader to picture; it does not establish completion.']:null;
    if(skill)return {general:false,question:'Which communication skill does the example illustrate?',choices:[skill[1],skill[0]],answer:1,feedback:skill[2]};
  }
  const focus=style==='Analytical'?'Connect a conclusion to relevant facts and reasoning':style==='Amiable'?'Acknowledge people’s concerns with considerate wording':style==='Driver'?'Make the existing action or decision easy to find':style==='Expressive'?'Introduce the big picture before its details':'Choose wording that preserves your intended meaning';
  return {general:true,question:style?`Which approach may help a reader who prefers ${style} communication?`:'Which approach is useful across communication styles?',choices:['Make the message sound more certain than the source',focus],answer:1,feedback:focus+'. Communication styles are tendencies; adapting presentation does not authorize changing facts or commitments.'};
}
