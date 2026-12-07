import {communicationStyles,StyleGlyph} from './discoverScreen';
import type {ReaderState,WritingStyle} from '../services/readerState';
import {WorkspaceIcon} from './workspaceIcon';
import '../understandTheme.css';

// Decorative icons remain local to Understand; labels carry their accessible meaning.
function ReaderPanelIcon({kind}:{kind:'mail'|'notice'|'target'|'book'}) {
  const paths={mail:['M3 5h18v14H3Z','m3 5 9 8 9-8'],notice:['M10 17a7 7 0 1 1 0-14 7 7 0 0 1 0 14','m15 15 6 6'],target:['M19 10a8 8 0 1 1-5-5','M16 3v5h5','m11 13 8-8','M15 12a3 3 0 1 1-3-3'],book:['M12 5v16','M12 5C8 2 4 3 2 4v15c4-2 7-1 10 2 3-3 6-4 10-2V4c-2-1-6-2-10 1']};
  return <span className="readerPanelIcon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">{paths[kind].map(path=><path key={path} d={path}/>)}</svg></span>;
}

const characteristicLabels:Record<WritingStyle,Record<string,string>>={
  Expressive:{enthusiasm:'energetic or enthusiastic wording',vision:'ideas, achievements or overall vision',motivation:'encouragement or motivational language'},
  Amiable:{warmth:'warm, considerate language',teamwork:'relationships or collaboration',empathy:'consideration of effects on people'},
  Driver:{directness:'direct, concise wording',actions:'specific requested actions or decisions',outcomes:'results or objectives'},
  Analytical:{structure:'logical or step-by-step organization',evidence:'specific facts or supporting evidence',technicalDetail:'technical terminology with supporting detail'},
};
const writingFocus:Record<WritingStyle,string>={
  Expressive:'Lead with the bigger picture and present your ideas with energy. Recognize achievements only when supported by your information.',
  Amiable:'Use a warm, cooperative tone and acknowledge effects on people. Offer support or commitments only when they reflect what you intend to do.',
  Driver:'Lead with the result or decision, then state the necessary detail and action clearly. Direct wording should preserve uncertainty and conditions, not increase factual certainty.',
  Analytical:'Organize your reply logically, support claims with the facts you have, and explain relevant details step by step. Keep missing information and uncertainty explicit.',
};
interface ReaderProps {receivedEmail:string;disabled:boolean;analyzing:boolean;reader:ReaderState;onChange:(value:string)=>void;onAnalyze:()=>void}
export function UnderstandScreen({receivedEmail,disabled,analyzing,reader,onChange,onAnalyze}:ReaderProps) {
  const result=!reader.outdated?reader.result:null;
  const guidance=communicationStyles.find(style=>style.name===result?.primaryStyle);
  // Display only source-grounded, allowed pairings from the validated result, never arbitrary model prose.
  const observations=(result?.observations||[]).filter(item=>item.excerpt&&receivedEmail.includes(item.excerpt)&&characteristicLabels[item.style]?.[item.characteristic]).slice(0,3);
  return <section className="journeyScreen readerScreen" aria-labelledby="understandTitle">
    <div className="workspaceIntro"><div><p className="eyebrow">STAGE 2 · UNDERSTAND</p><h1 id="understandTitle">Understand how your reader <span>communicates.</span></h1><p>Paste an email you've received. Ritmo will examine its writing characteristics and help you consider how to respond.</p></div></div>
    <div className="readerAnalysisGrid">
      <section className="panel readerInput"><div className="readerInputHeading"><ReaderPanelIcon kind="mail"/><div><label htmlFor="receivedEmail">Paste the email you received</label><p id="readerPrivacy" className="fieldHint">Avoid including passwords, sensitive personal information, or confidential details you aren't authorized to share.</p></div></div><textarea id="receivedEmail" aria-describedby="readerPrivacy" disabled={disabled} maxLength={20000} value={receivedEmail} onChange={event=>onChange(event.target.value)} placeholder="Paste the message you'd like Ritmo to analyze..."/><div className="readerInputActions"><span>{receivedEmail.length.toLocaleString()} / 20,000</span><button className="button primaryButton" disabled={disabled||!receivedEmail.trim()} onClick={onAnalyze}>{analyzing?'Analyzing…':'Analyze Writing Style'}</button></div><div className="readerProcessing"><WorkspaceIcon name="shield"/><p className="fieldHint">Analysis runs only when requested. Ollama processes locally; selecting Gemini sends the email and analysis context to Google. Ritmo keeps no draft history and sends no email. Avoid confidential information, especially with free-tier cloud processing.</p></div></section>
      <section className={`readerResults ${guidance?`style${guidance.name}`:''}`} aria-label="Writing-style analysis" aria-busy={analyzing}>
        <div role="status" aria-live="polite">{analyzing&&<p>Examining the writing sample…</p>}{reader.error&&<p className="readerError">{reader.error}</p>}{reader.outdated&&<p className="readerWarning">Email changed. Previous analysis is outdated. Analyze again for a new suggestion, or continue without a style.</p>}</div>
        <section className="readerSuggestion readerAnalysisCard"><span className="readerPanelIcon" aria-hidden="true">{result?.primaryStyle?<StyleGlyph name={result.primaryStyle}/>:<WorkspaceIcon name="info"/>}</span><div className="readerSuggestionName"><p className="eyebrow">Suggested Writing Style</p>
        <h2 className={result?.primaryStyle?`readerStyle style${result.primaryStyle}`:''}>{result?result.primaryStyle||'Inconclusive':'No current analysis'}</h2></div>
        <p>{result?.primaryStyle?'Based on characteristics observed in the email. This is a tentative suggestion, not a confirmed assessment.':result?'Ritmo could not make a clear style suggestion from this email. Continue without a style, or choose one in Compose.':'Analyze the email for a suggestion, or continue to Compose without one.'}</p>
        </section>
        {result&&<section className="readerLearning readerAnalysisCard" aria-labelledby="readerNotice"><ReaderPanelIcon kind="notice"/><div className="readerCardContent"><h3 id="readerNotice">What to notice in this message</h3>{observations.length?<ul className="readerObservations">{observations.map((item,index)=>{
          const anchor=item.explanationEvidence&&item.excerpt.includes(item.explanationEvidence)?item.explanationEvidence:item.excerpt;
          const quote=anchor.slice(0,180);
          return <li key={index}><p>This passage suggests {characteristicLabels[item.style][item.characteristic]}, associated with {item.style} writing.</p><blockquote>{quote}{anchor.length>180&&<span aria-label="excerpt continues">…</span>}</blockquote></li>;
        })}</ul>:<p>No verified observations are available to display.</p>}<p className="fieldHint">Quotations match the submitted message; their style interpretations remain tentative and may not capture the whole message.</p></div></section>}
        {result&&<section className="readerLearning readerFocus readerAnalysisCard"><ReaderPanelIcon kind="target"/><div className="readerCardContent"><h3>Writing focus for your reply</h3><p>{result.primaryStyle?writingFocus[result.primaryStyle]:'Keep your reply clear and faithful to your information. No communication style is being applied; you can choose one in Compose.'}</p></div></section>}
        {guidance&&<section className={`readerGuidance readerAnalysisCard style${guidance.name}`} aria-label="Reader communication guidance"><ReaderPanelIcon kind="book"/><div className="readerCardContent"><p className="readerGuideLabel">Reader guide</p><h3>How to communicate with {guidance.name==='Driver'?'a':'an'} {guidance.name} reader</h3><ul>{guidance.characteristics.map(point=><li key={point}>{point}</li>)}</ul></div></section>}
        <p className="fieldHint">These characteristics describe patterns of communication, not fixed personality types. A person may demonstrate characteristics of multiple styles depending on the situation.</p>
      </section>
    </div>
  </section>;
}
