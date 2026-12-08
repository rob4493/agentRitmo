import {meaningResolutions,restoreMeaning,hasUnresolvedMeaning,sourceIntentionPending,type MeaningResolution,type SourceIntention} from './services/meaningResolution';
import React, {useEffect, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {initialReader,editReceived,receiveAnalysis,reviewReader,currentReaderContext,analyzeReceivedEmail} from './services/readerState';
import type {WritingStyle} from './services/readerState';
import {ApiError, postJson} from './services/api';
import {createReviewRequestGate} from './services/reviewRequests';
import type {ReviewRequestToken} from './services/reviewRequests';
import {initialReview, changeDraft, validateDraft, approveDraft, rejectDraft, hasCurrentValidation, canCopyApprovedDraft,clearApproval} from './services/reviewState';
import {BackendHealthCheck,MaintenanceNotice} from './components/serviceAvailability';
import {BetaAccess} from './components/betaAccess';
import {ComposeContext} from './components/composeContext';
import {createComposeRequest,requestAdaptation} from './services/composeState';
import {DiscoverScreen, UnderstandScreen} from './components/journeyScreens';
import {StageProgress} from './components/stageProgress';
import {IntegratedReview} from './components/integratedReview';
import {ReviewActions} from './components/reviewActions';
import {WorkspaceIcon} from './components/workspaceIcon';
import type {AudienceContext, AmbiguityQuestion, AnalysisResult, ImprovementResult, ValidationResult, AdaptationResult} from './types/contracts';
import './styles.css';
import './discoverTheme.css';
import './composeTheme.css';
import './workspaceTheme.css';

export function App() {
  const [stage,setStage] = useState(0);
  const [reader,setReader] = useState(initialReader);
  const [receivedEmail,setReceivedEmail] = useState('');
  const screenRef = useRef<HTMLDivElement>(null);
  useEffect(()=>{screenRef.current?.focus();window.scrollTo({top:0});},[stage]);
  const [originalDraft,setOriginal] = useState('');
  // No removed UI field may contribute hidden demonstration preferences.
  const audience:AudienceContext={group:'Reader',technicalBackground:'',preferences:'',communicationObjectives:'',requiredDetails:''};
  const [questions,setQuestions] = useState<AmbiguityQuestion[]>([]);
  const [answers,setAnswers] = useState<Record<string,string>>({});
  const [analysis,setAnalysis] = useState<AnalysisResult|null>(null);
  const [improvedDraft,setImproved] = useState('');
  const [result,setResult] = useState<ImprovementResult|null>(null);
  const [adaptation,setAdaptation] = useState<AdaptationResult|null>(null);
  const [adaptationEdited,setAdaptationEdited] = useState(false);
  const requestLock = useRef(false);
  const reviewGate = useRef(createReviewRequestGate());
  useEffect(()=>()=>reviewGate.current.invalidate(),[]);
  const [validation,setValidation] = useState<ValidationResult|null>(null);
  const [review,setReview] = useState(initialReview);
  const [pendingAction,setPendingAction] = useState<'improve'|'adapt'|'validate'|'reader'|null>(null);
  const [message,setMessage] = useState('');
  const draftRef = useRef<HTMLTextAreaElement>(null);
  const clarificationRef = useRef<HTMLHeadingElement>(null);
  const busy=pendingAction!==null;
  const [sourceIntention,setSourceIntention]=useState<SourceIntention|null>(null);
  const sourceIntentionRef=useRef<SourceIntention|null>(null);
  function updateSourceIntention(value:SourceIntention|null){sourceIntentionRef.current=value;setSourceIntention(value);}
  const currentView=useRef({originalDraft,improvedDraft,receivedEmail,review,validation,result,style:adaptation?.targetStyle||null,token:reviewGate.current.snapshot()});
  currentView.current={originalDraft,improvedDraft,receivedEmail,review,validation,result,style:adaptation?.targetStyle||null,token:reviewGate.current.snapshot()};
  const clarifications = questions.filter(question=>answers[question.ambiguityId]?.trim()).map(question=>({ambiguityId:question.ambiguityId,sourcePassage:question.sourcePassage,answer:answers[question.ambiguityId].trim()}));
  useEffect(()=>{if(stage===2&&questions.length) clarificationRef.current?.focus();},[questions.length,stage]);

  // Keep the original revision safeguards: every content/context edit invalidates all previous review results.
  function invalidate(rejected=false) {reviewGate.current.invalidate();setReview(state=>rejected?rejectDraft(state):changeDraft(state));setValidation(null);setMessage('');}
  function discardOutput(rejected=false) {if(rejected)updateSourceIntention(null);setAdaptation(null);setAdaptationEdited(false);setResult(null);setImproved('');setAnalysis(null);invalidate(rejected);}
  function changeSource(value:string) {setOriginal(value);setQuestions([]);setAnswers({});if(sourceIntentionRef.current){setAnalysis(null);setAdaptationEdited(true);invalidate();}else discardOutput();}
  function startAction(action:NonNullable<typeof pendingAction>) {if(requestLock.current)return false;requestLock.current=true;setPendingAction(action);return true;}
  function finishAction(token:ReviewRequestToken) {if(!reviewGate.current.owns(token))return;requestLock.current=false;setPendingAction(null);}
  async function analyzeReader() {
    if(!startAction('reader'))return;setReader(initialReader);discardOutput();
    const token=reviewGate.current.begin();
    try {const next=await analyzeReceivedEmail(receivedEmail);if(reviewGate.current.isCurrent(token))setReader(receiveAnalysis(next));}
    catch(error) {if(reviewGate.current.isCurrent(token))setReader({...initialReader,error:error instanceof Error?error.message:'Ritmo is temporarily unavailable. Please try again shortly.'});}
    finally {finishAction(token);}
  }
  function changeIncoming(value:string) {setReceivedEmail(value);setReader(state=>editReceived(state));setQuestions([]);setAnswers({});discardOutput();}
  function chooseReader(style:WritingStyle|null) {setReader(state=>reviewReader(state,style));discardOutput();}
  const readerContext=currentReaderContext(receivedEmail,reader);
  function navigateStage(next:number) {setStage(Math.min(2,Math.max(0,next)));}
  function reportError(error:unknown) {
    if(error instanceof ApiError && error.questions.length) setQuestions(error.questions);
    setMessage(error instanceof Error ? error.message : 'Ritmo is temporarily unavailable. Please try again shortly.');
  }
  async function improve() {
    if(!startAction('improve'))return;discardOutput();
    const token=reviewGate.current.begin();
    try {
      const request = {originalDraft,audience,clarifications,communicationMode:'shared'};
      // Preflight is deterministic; the server independently enforces clarification before a single generation call.
      const checked = await postJson<AnalysisResult>('analyze',request);
      if(!reviewGate.current.isCurrent(token))return;
      setAnalysis(checked);
      if(checked.ambiguities.length) {setQuestions(current=>[...current,...checked.ambiguities.filter(question=>!current.some(item=>item.ambiguityId===question.ambiguityId))]);setMessage('Clarify the action or deadline, then prepare and improve again.');return;}
      const next = await postJson<ImprovementResult>('improve',request);
      if(!reviewGate.current.isCurrent(token))return;
      setResult(next);setAnalysis(next.analysis);setImproved(next.improvedDraft);setValidation(next.validation);setReview(state=>validateDraft(state));
    } catch(error) {if(reviewGate.current.isCurrent(token))reportError(error);}
    finally {finishAction(token);}
  }
  async function adaptResponse() {
    if(!startAction('adapt'))return;discardOutput();
    const token=reviewGate.current.begin();
    try {
      const request=createComposeRequest(receivedEmail,originalDraft,reader,audience,clarifications);
      const next=await requestAdaptation(request);
      if(!reviewGate.current.isCurrent(token))return;
      setAdaptation(next);setAdaptationEdited(false);setResult(next);setAnalysis(next.analysis);setImproved(next.improvedDraft);setValidation(next.validation);setReview(state=>validateDraft(state));
      setMessage('Adaptation ready. Your original response is unchanged. Review the changes and warnings below, then decide what to use.');
    } catch(error) {if(reviewGate.current.isCurrent(token))reportError(error);}
    finally {finishAction(token);}
  }
  async function revalidate(nextDraft=improvedDraft,alreadyInvalidated=false) {
    if(sourceIntentionPending(sourceIntentionRef.current,originalDraft)){setMessage('Write the changed intention in the corresponding original passage before revalidating.');document.getElementById('original')?.focus();return;}
    if(!startAction('validate'))return;if(!alreadyInvalidated)invalidate();
    const token=reviewGate.current.begin();
    try {const next=await postJson<ValidationResult>(adaptation?'adaptResponse/validate':'validate',{originalDraft,improvedDraft:nextDraft,audience,clarifications,...(adaptation?{receivedEmail}:{})});if(!reviewGate.current.isCurrent(token))return;setValidation(next);setReview(state=>validateDraft(state));if(sourceIntentionRef.current&&!sourceIntentionPending(sourceIntentionRef.current,originalDraft))updateSourceIntention(null);}
    catch(error) {if(reviewGate.current.isCurrent(token))reportError(error);}
    finally {finishAction(token);}
  }
  async function restoreOriginalPassage(item:MeaningResolution,revision:number,context:string,style:WritingStyle|null) {
    const current=currentView.current;
    if(requestLock.current||!current.validation||current.review.revision!==revision||current.receivedEmail!==context||current.style!==style||!reviewGate.current.isCurrent(current.token)||!hasCurrentValidation(current.review))return;
    const verified=meaningResolutions(current.originalDraft,current.improvedDraft,current.validation.findings).find(candidate=>candidate.id===item.id&&candidate.sourceSnapshot===item.sourceSnapshot&&candidate.outputSnapshot===item.outputSnapshot);
    if(!verified)return;
    const next=restoreMeaning(current.originalDraft,current.improvedDraft,verified);if(next===null)return;
    invalidate();setImproved(next);setAdaptationEdited(true);
    // Existing deterministic validation owns the new revision. Failure leaves
    // approval invalid, and stale responses cannot overwrite subsequent edits.
    await revalidate(next,true);
  }
  function recordIntention(passage:string,choice:number,revision:number) {
    const current=currentView.current;
    if(requestLock.current||current.review.revision!==revision||!reviewGate.current.isCurrent(current.token)||!current.originalDraft.includes(passage))return;
    setReview(state=>clearApproval(state));
    if(choice===1){updateSourceIntention({source:current.originalDraft,passage});setMessage('Write the new intention in the corresponding original passage, keeping surrounding source text unchanged. Then revalidate the current response.');}
    if(choice===0&&sourceIntentionRef.current?.passage===passage)updateSourceIntention(null);
  }
  function focusOriginalIntention() {
    const editor=document.getElementById('original') as HTMLTextAreaElement|null;editor?.focus();
    const passage=sourceIntentionRef.current?.passage;const at=passage?originalDraft.indexOf(passage):-1;
    if(at>=0&&passage)editor?.setSelectionRange?.(at,at+passage.length);
  }
  function approvalBlocked() {
    const current=currentView.current;
    return requestLock.current||!reviewGate.current.isCurrent(current.token)||!current.result||!current.validation||hasUnresolvedMeaning(current.originalDraft,current.improvedDraft,current.validation.findings,sourceIntentionRef.current);
  }
  function approveCurrent() {if(approvalBlocked())return;setReview(state=>approveDraft(state));}
  async function copyApproved() {
    const current=currentView.current;
    if(approvalBlocked()||!current.improvedDraft.trim()||!canCopyApprovedDraft(current.review))return;
    const token=current.token;
    try {await navigator.clipboard.writeText(current.improvedDraft);if(reviewGate.current.isCurrent(token))setMessage('Approved draft copied.');}
    catch {if(reviewGate.current.isCurrent(token))setMessage('Clipboard unavailable. Select and copy the approved draft manually.');}
  }
  const meaningBlocked=Boolean(validation&&hasUnresolvedMeaning(originalDraft,improvedDraft,validation.findings,sourceIntention));
  const canApprove=Boolean(result&&validation&&improvedDraft.trim()&&!busy&&hasCurrentValidation(review)&&!review.approved&&!meaningBlocked);
  const canCopy=Boolean(result&&validation&&improvedDraft.trim()&&!busy&&!meaningBlocked&&canCopyApprovedDraft(review));
  const draftActions = <ReviewActions busy={busy} approved={review.approved} hasValidation={Boolean(validation)} canApprove={canApprove} canCopy={canCopy} revalidating={pendingAction==='validate'} onEdit={()=>requestAnimationFrame(()=>draftRef.current?.focus())} onRegenerate={()=>void(adaptation?adaptResponse():improve())} onRevalidate={()=>void revalidate()} onReject={()=>{discardOutput(true);setMessage('Response rejected. Your original is retained.');}} onApprove={approveCurrent} onCopy={()=>void copyApproved()}/>;
  return <div className={`appShell discoverActive unifiedWorkspace ${stage===1?'readerActive':''}`}>
    <header className="appHeader"><button className="brand brandButton" disabled={busy} onClick={()=>setStage(0)} aria-label="Ritmo — Discover"><img src="/brand/ritmoMonogram.svg" alt=""/><span className="brandName">Ritmo</span></button><span className="headerDivider"/><div className="workspaceName">Communication Workspace<small>Communication learning platform</small></div></header>
    <BackendHealthCheck/><main className="workspace"><MaintenanceNotice/>
      <details className="privacyDisclosure"><summary><WorkspaceIcon name="shield"/>Privacy &amp; processing</summary><p className="fieldHint" role="note">Processing privacy: Ollama runs locally. If the server selects Google Gemini, your submitted draft, incoming context and clarifications are sent to Google for cloud processing. Free-tier inputs and outputs may be used to improve Google’s products. Do not submit personal, sensitive or confidential information. Mock mode performs no model inference.</p></details>
      {import.meta.env.VITE_INFERENCE_ENABLED==='false'&&<p className="launchNotice" role="status"><WorkspaceIcon name="info"/><span>Live AI functionality is not yet activated. You can explore Ritmo’s communication guidance.</span></p>}
      <StageProgress stage={stage} disabled={busy} onNavigate={navigateStage}/>
      <div ref={screenRef} tabIndex={-1} className="screenContent" aria-label={['Discover','Understand the reader','Compose and review'][stage]}>
      {stage===0&&<DiscoverScreen onStart={()=>setStage(1)}/>}
      {stage===1&&<><UnderstandScreen receivedEmail={receivedEmail} reader={reader} analyzing={pendingAction==='reader'} disabled={busy} onAnalyze={analyzeReader} onChange={changeIncoming}/></>}
      {stage===2&&<>
      <div className="composeWorkspace">
        <div className="editorColumn">
<section className="workspaceIntro composeIntro" id="improve"><div><p className="eyebrow">STAGE 3 · COMPOSE & REVIEW</p><h1>Your response.<br/><span>Your meaning.</span></h1><p>Write, adapt and review your response in one place.</p></div><span className="modeBadge">English · Review required</span></section>
          <ComposeContext receivedEmail={receivedEmail} selectedStyle={readerContext?.selectedStyle||null} modelStyle={reader.outdated?null:reader.result?.primaryStyle||null} manualChoice={reader.reviewed} disabled={busy} onSelect={chooseReader}/>

          {questions.length>0&&<section className="clarificationCard panel" id="clarifications"><div className="clarificationHeading"><WorkspaceIcon name="alert"/><div><h2 ref={clarificationRef} tabIndex={-1}>Clarify before generation</h2><p>Your answers are sender-confirmed context. The original draft stays intact.</p></div></div>{questions.map((question,index)=><label key={question.ambiguityId}><span className="questionNumber">{index+1}.</span> {question.question}<blockquote>{question.sourcePassage}</blockquote><input disabled={busy} maxLength={1000} value={answers[question.ambiguityId]||''} onChange={event=>{setAnswers({...answers,[question.ambiguityId]:event.target.value});discardOutput();}}/></label>)}</section>}
          <div className="draftGrid">
            <section className="draftPanel panel"><div className="draftHeading"><WorkspaceIcon name="document"/><h2>Your original response</h2><span className="inputBadge">Input</span></div><label className="visuallyHidden" htmlFor="original">Your original response</label><div className="draftInput"><textarea id="original" disabled={busy} maxLength={20000} value={originalDraft} onChange={event=>changeSource(event.target.value)} placeholder="Write your response here. Include the facts, questions and commitments you want to preserve…" spellCheck/></div><div className="draftFooter"><span className="characterCount">{originalDraft.length.toLocaleString()} / 20,000</span></div><div className="generateRow"><p>Your original response stays unchanged.</p><button className="button primaryButton" disabled={busy||!originalDraft.trim()} onClick={()=>void(readerContext.selectedStyle?adaptResponse():improve())}>{busy&&(pendingAction==='adapt'||pendingAction==='improve')?<span className="spinner"/>:<WorkspaceIcon name="spark"/>}{pendingAction==='adapt'?'Adapting…':pendingAction==='improve'?'Improving…':readerContext.selectedStyle?'Adapt my response':'Improve clarity'}</button></div></section>
            <section className={`draftPanel improvedPanel panel ${result?'hasResult':''}`}><div className="draftHeading"><WorkspaceIcon name="spark"/><h2>{adaptation?'Suggested adaptation':'Suggested response'}</h2><span className={`outputBadge ${result?.isMock?'mockBadge':''}`}>{result?(adaptationEdited?'Edited by you':result.isMock?'Mock demo':'AI generated'):'Awaiting draft'}</span></div><label className="visuallyHidden" htmlFor="improved">Improved message — review and edit</label><div className="draftInput"><textarea ref={draftRef} id="improved" disabled={busy||!result} maxLength={20000} value={improvedDraft} onChange={event=>{setImproved(event.target.value);setAdaptationEdited(true);invalidate();}} placeholder={(pendingAction==='improve'||pendingAction==='adapt')?'':'Your suggested message will appear here.\n\nReview every fact, uncertainty, deadline and requested action before approving.'} spellCheck/>{(pendingAction==='improve'||pendingAction==='adapt')&&<div className="generatingState" role="status"><span className="spinner"/><strong>{pendingAction==='adapt'?'Adapting your response':'Improving clarity'}</strong><span>Facts and findings will be ready for your review.</span></div>}</div><div className="draftFooter"><span className={`draftState ${review.approved?'isApproved':''}`}>{review.approved?<><WorkspaceIcon name="check"/>Approved by you</>:validation?'Checks completed · Human review required':result?'Edited · Revalidate before approval':'Your review comes next'}</span><span className="characterCount">{improvedDraft.length.toLocaleString()} / 20,000</span></div><div className="outputNotice"><WorkspaceIcon name="info"/><p>{result?.isMock?'Mock demonstration: paragraph spacing only. This is not an AI rewrite.':'AI drafts and automated checks can miss or change meaning. Your approval is always required.'}</p></div></section>
          </div>
          {result&&<a className="textLink reviewJump" href="#integratedReview">Review changes and warnings ↓</a>}<div className="workspaceMessage" role="status" aria-live="polite">{message&&<p className="inlineNotice"><WorkspaceIcon name="info"/>{message}</p>}</div>
          {result&&<IntegratedReview reviewRevision={review.revision} receivedEmail={receivedEmail} originalDraft={originalDraft} improvedDraft={improvedDraft} validation={validation} result={result} preservationWarnings={!adaptationEdited?adaptation?.preservationWarnings||[]:[]} actions={draftActions} targetStyle={adaptation?.targetStyle||null} resolutionBusy={busy} intentionNeedsSource={sourceIntentionPending(sourceIntention,originalDraft)} onRestoreMeaning={item=>void restoreOriginalPassage(item,review.revision,receivedEmail,adaptation?.targetStyle||null)} onIntentionChoice={(passage,choice)=>recordIntention(passage,choice,review.revision)} onEditSource={focusOriginalIntention}/>}
        </div>
      </div>
      </>}
      </div>
      {stage>0&&<nav className="journeyNavigation" aria-label="Stage navigation"><button className="button secondaryButton" disabled={busy} onClick={()=>setStage(stage-1)}>← Back to {['Discover','Understand'][stage-1]}</button>{stage===1&&<button className="button primaryButton" disabled={busy} onClick={()=>navigateStage(2)}>Continue to Compose &amp; Review →</button>}</nav>}
      <footer className="workspaceFooter"><span>Ritmo · Human-centered communication</span><span>Independent prototype · No email sending</span></footer>
    </main>
  </div>;
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><BetaAccess><App/></BetaAccess></React.StrictMode>);
