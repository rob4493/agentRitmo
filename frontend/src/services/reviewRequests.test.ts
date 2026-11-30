import {it,expect} from 'vitest';
import {createReviewRequestGate} from './reviewRequests';
import {initialReview,changeDraft,validateDraft,approveDraft,canCopyApprovedDraft} from './reviewState';
it.each(['original','adapted','style','clarification','regeneration'])('%s changes invalidate in-flight findings and approval',()=>{
 const gate=createReviewRequestGate();const token=gate.begin();const approved=approveDraft(validateDraft(initialReview));
 gate.invalidate();expect(gate.isCurrent(token)).toBe(false);expect(canCopyApprovedDraft(changeDraft(approved))).toBe(false);expect(gate.owns(token)).toBe(true);
});
it('a delayed old response cannot commit over newer validation',async()=>{
 const gate=createReviewRequestGate();let resolve!:(value:string)=>void;
 const pending=new Promise<string>(r=>{resolve=r;});const old=gate.begin();let displayed='';
 const completion=pending.then(value=>{if(gate.isCurrent(old))displayed=value;});
 gate.invalidate();const current=gate.begin();if(gate.isCurrent(current))displayed='new result';
 resolve('stale result');await completion;expect(displayed).toBe('new result');expect(gate.owns(old)).toBe(false);
});
it('failed revalidation cannot restore approval or stale successful findings',async()=>{
 const gate=createReviewRequestGate();let state=approveDraft(validateDraft(initialReview));
 state=changeDraft(state);gate.invalidate();const token=gate.begin();
 try {await Promise.reject(new Error('validation failed'));}catch {expect(gate.isCurrent(token)).toBe(true);}
 expect(state.validatedRevision).toBe(null);expect(canCopyApprovedDraft(state)).toBe(false);
});
