import type {Finding} from '../types/contracts';
import {exactReviewReference} from '../services/reviewComparison';

export function FindingList({findings,originalDraft,improvedDraft,receivedEmail='',findingIds}:{findings:Finding[];findingIds?:string[];originalDraft?:string;improvedDraft?:string;receivedEmail?:string}) {
  return <>{findings.map((finding,index)=>{
    const incoming=finding.category==='incomingContextAddition'&&!!exactReviewReference(receivedEmail,finding.sourceEvidence);
    const source=originalDraft!==undefined&&!!exactReviewReference(originalDraft,finding.sourceEvidence);
    const output=improvedDraft!==undefined&&!!exactReviewReference(improvedDraft,finding.generatedText);
    return <article className="finding" key={index} id={findingIds?.[index]}><span className="findingCategory">{finding.category.replace(/([a-z])([A-Z])/g,'$1 $2')}</span><p>{finding.explanation}</p>{findingIds&&<small>{finding.severity} · {finding.reviewMethod}</small>}{finding.sourceEvidence&&<><span className="evidenceLabel">{incoming?'Incoming context — not sender authority':source?'Original source wording':'Check-supplied source reference — not located in these drafts'}</span><blockquote>{finding.sourceEvidence}</blockquote></>}{finding.generatedText&&<details><summary>{output?'Adapted evidence':'Check-supplied adapted reference — not located in this draft'}</summary><blockquote>{finding.generatedText}</blockquote></details>}<small>{finding.suggestedAction}</small></article>;
  })}</>;
}
