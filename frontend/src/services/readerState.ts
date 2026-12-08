import {apiFetch} from './api';
import {publicFailureMessage,serviceWaitMilliseconds,unavailableMessage} from './serviceAvailability';
export type WritingStyle='Expressive'|'Amiable'|'Driver'|'Analytical';
export interface ReaderObservation {style:WritingStyle;characteristic:string;excerpt:string;explanation?:string;explanationEvidence?:string|null}
export interface ReaderResult {primaryStyle:WritingStyle|null;uncertainty:'tentative'|'mixed'|'insufficientEvidence';uncertaintyReason?:'weakSignals'|'competingInterpretations'|'contextLimited'|null;observations:ReaderObservation[];explanation:string;limitations:string[]}
export interface ReaderState {result:ReaderResult|null;outdated:boolean;selectedStyle:WritingStyle|null;reviewed:boolean;error:string}
export const initialReader:ReaderState={result:null,outdated:false,selectedStyle:null,reviewed:false,error:''};
export function editReceived(state:ReaderState):ReaderState {return {...initialReader,result:state.result,outdated:Boolean(state.result)};}
export function receiveAnalysis(result:ReaderResult):ReaderState {return {...initialReader,result};}
export function reviewReader(state:ReaderState,selectedStyle:WritingStyle|null):ReaderState {return {...state,result:state.outdated?null:state.result,outdated:false,selectedStyle,reviewed:true};}
// A carried suggestion is usable context, not explicit human confirmation. Manual choices (including clearing) take precedence.
export function currentReaderContext(receivedEmail:string,state:ReaderState) {return {receivedEmail,analysis:state.outdated?null:state.result,selectedStyle:state.outdated?null:state.reviewed?state.selectedStyle:state.result?.primaryStyle||null};}
export async function analyzeReceivedEmail(receivedEmail:string):Promise<ReaderResult> {
  const controller=new AbortController();
  const timeoutId=setTimeout(()=>controller.abort(),serviceWaitMilliseconds);
  try {
    const response=await apiFetch('readerAnalysis',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({receivedEmail}),signal:controller.signal});
    if(!response.ok) {const body=await response.json().catch(()=>null);throw new Error(publicFailureMessage(response.status,body?.detail));}
    const result=await response.json();
    if(!result||!Array.isArray(result.observations)||result.observations.length>3||!Array.isArray(result.limitations)||typeof result.explanation!=='string') throw new Error('The backend returned an invalid analysis. Please try again.');
    return result;
  } catch(error) {if(controller.signal.aborted||error instanceof TypeError) throw new Error(unavailableMessage);throw error;}
  finally {clearTimeout(timeoutId);}
}
