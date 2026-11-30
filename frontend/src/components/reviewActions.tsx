import type {ReactNode} from 'react';
interface ReviewActionsProps {busy:boolean;approved:boolean;hasValidation:boolean;canApprove:boolean;canCopy:boolean;onEdit:()=>void;onRegenerate:()=>void;onRevalidate:()=>void;onReject:()=>void;onApprove:()=>void;onCopy:()=>void;revalidating:boolean;children?:ReactNode}
export function ReviewActions({busy,approved,hasValidation,canApprove,canCopy,onEdit,onRegenerate,onRevalidate,onReject,onApprove,onCopy,revalidating}:ReviewActionsProps) {
  return <section className="workflowActions panel" aria-label="Review and approval">
    <div className="actionGroup"><button className="button secondaryButton" disabled={busy} onClick={onEdit}>Edit response</button>{!hasValidation&&<button className="button secondaryButton" disabled={busy} onClick={onRevalidate}>{revalidating?'Revalidating…':'Revalidate response'}</button>}</div>
    <details className="secondaryReviewActions"><summary>More review options</summary><div className="actionGroup"><button className="button secondaryButton" disabled={busy} onClick={onRegenerate}>Regenerate</button>{hasValidation&&<button className="button secondaryButton" disabled={busy} onClick={onRevalidate}>Revalidate response</button>}<button className="button secondaryButton rejectButton" disabled={busy} onClick={onReject}>Reject</button></div></details>
    <div className="actionGroup approvalActions"><button className="button primaryButton" disabled={busy||!canApprove} onClick={onApprove}>{approved?'Approved':'Approve response'}</button><button className="button secondaryButton" disabled={busy||!canCopy} onClick={onCopy}>Copy approved response</button></div>
    <p className="approvalHint">Approval applies to this exact response. Any edit or regeneration requires fresh review.</p>
  </section>;
}
