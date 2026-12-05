import {it,expect,vi,beforeEach} from 'vitest';
const hooks=vi.hoisted(()=>({states:[] as any[],refs:[] as any[],si:0,ri:0,api:vi.fn(),generate:vi.fn(),copy:vi.fn()}));
vi.mock('react',async load=>{const actual=await load<typeof import('react')>();const mocked={...actual,useState:(initial:any)=>{const i=hooks.si++;if(!(i in hooks.states))hooks.states[i]=typeof initial==='function'?initial():initial;return [hooks.states[i],(next:any)=>{hooks.states[i]=typeof next==='function'?next(hooks.states[i]):next;}];},useRef:(initial:any)=>{const i=hooks.ri++;return hooks.refs[i]??(hooks.refs[i]={current:initial});},useEffect:()=>{}};return {...mocked,default:mocked};});
vi.mock('react-dom/client',()=>({createRoot:()=>({render:vi.fn()})}));
vi.mock('./services/api',()=>({postJson:(...args:any[])=>hooks.api(...args),ApiError:class extends Error {questions=[];}}));
vi.mock('./services/composeState',async load=>({...await load<typeof import('./services/composeState')>(),requestAdaptation:(...args:any[])=>hooks.generate(...args)}));
import {IntegratedReview} from './components/integratedReview';
import {ComposeContext} from './components/composeContext';
import {StageProgress} from './components/stageProgress';
import {meaningResolutions} from './services/meaningResolution';
import type {Finding} from './types/contracts';
let App:typeof import('./main').App;
const a="I'm planning to share an update after the meeting.",b='I will share an update right after the meeting.';
const finding:Finding={category:'unsupportedCommitment',severity:'warning',reviewMethod:'deterministic',sourceEvidence:a,generatedText:b,explanation:'Potential commitment change',suggestedAction:'Review'};
const validation={findings:[finding],semanticStatus:'unavailable',status:'reviewRequired',limitation:'limited',changeDetails:[]};
const clean={...validation,findings:[]};
function nodes(n:any):any[]{if(Array.isArray(n))return n.flatMap(nodes);if(!n?.props)return [];return [n,...nodes(n.props.children)];}
function render(){hooks.si=0;hooks.ri=0;return nodes(App());}
function component(type:any){return render().find(n=>n.type===type);}
function editor(id:string){return render().find(n=>n.type==='textarea'&&n.props.id===id);}
const flush=async()=>{for(let i=0;i<8;i++)await Promise.resolve();};
beforeEach(async()=>{
 hooks.states=[];hooks.refs=[];hooks.si=0;hooks.ri=0;hooks.api.mockReset();hooks.generate.mockReset();hooks.copy.mockReset();
 vi.stubGlobal('document',{getElementById:()=>({focus:vi.fn()})});vi.stubGlobal('navigator',{clipboard:{writeText:hooks.copy}});
 App=(await import('./main')).App;
 hooks.generate.mockResolvedValue({improvedDraft:b,targetStyle:'Amiable',provider:'gemini',isMock:false,validation,analysis:{},styleAdjustments:[],preservationWarnings:[]});
 hooks.api.mockResolvedValue(clean);
 component(StageProgress).props.onNavigate(2);
 editor('original').props.onChange({target:{value:a}});
 component(ComposeContext).props.onSelect('Amiable');
 const button=render().find(n=>n.type==='button'&&n.props.className==='button primaryButton');button.props.onClick();await flush();render();
});
it('blocks known changes, restores only on explicit acceptance, revalidates without generation, and requires fresh approval',async()=>{
 let review=component(IntegratedReview);expect(review.props.actions.props.canApprove).toBe(false);
 review.props.actions.props.onApprove();await review.props.actions.props.onCopy();expect(hooks.copy).not.toHaveBeenCalled();
 review.props.onIntentionChoice(a,0);expect(editor('improved').props.value).toBe(b);expect(hooks.api).not.toHaveBeenCalled();
 const item=meaningResolutions(a,b,[finding])[0];review=component(IntegratedReview);review.props.onRestoreMeaning(item);await flush();
 review=component(IntegratedReview);expect(editor('improved').props.value).toBe(a);expect(hooks.generate).toHaveBeenCalledTimes(1);
 expect(hooks.api).toHaveBeenCalledTimes(1);expect(hooks.api.mock.calls[0][0]).toBe('adaptResponse/validate');expect(hooks.api.mock.calls[0][1].improvedDraft).toBe(a);
 expect(review.props.actions.props.canCopy).toBe(false);expect(review.props.actions.props.canApprove).toBe(true);
 review.props.actions.props.onApprove();review=component(IntegratedReview);expect(review.props.actions.props.canCopy).toBe(true);
 editor('improved').props.onChange({target:{value:a+' Extra.'}});review=component(IntegratedReview);expect(review.props.validation).toBe(null);expect(review.props.actions.props.canCopy).toBe(false);
});
it('requires changed intention in the source and deterministically revalidates without regenerating',async()=>{
 component(IntegratedReview).props.onIntentionChoice(a,1);
 let review=component(IntegratedReview);review.props.actions.props.onRevalidate();await flush();expect(hooks.api).not.toHaveBeenCalled();
 editor('improved').props.onChange({target:{value:b}});review=component(IntegratedReview);expect(review.props.actions.props.canApprove).toBe(false);
 editor('original').props.onChange({target:{value:b}});review=component(IntegratedReview);expect(review).toBeTruthy();expect(review.props.validation).toBe(null);
 review.props.actions.props.onRevalidate();await flush();review=component(IntegratedReview);
 expect(hooks.api.mock.calls[0][1].originalDraft).toBe(b);expect(review.props.actions.props.canApprove).toBe(true);expect(review.props.actions.props.canCopy).toBe(false);expect(hooks.generate).toHaveBeenCalledTimes(1);
});
it('rejects stale restore and approval callbacks after an output revision',async()=>{
 const old=component(IntegratedReview),item=meaningResolutions(a,b,[finding])[0];
 editor('improved').props.onChange({target:{value:b+' Extra.'}});
 old.props.onRestoreMeaning(item);old.props.actions.props.onApprove();await flush();
 expect(hooks.api).not.toHaveBeenCalled();expect(editor('improved').props.value).toBe(b+' Extra.');expect(component(IntegratedReview).props.actions.props.canCopy).toBe(false);
});
it('leaves checks and approval invalid if deterministic revalidation fails',async()=>{
 hooks.api.mockRejectedValueOnce(new Error('Unavailable'));
 component(IntegratedReview).props.onRestoreMeaning(meaningResolutions(a,b,[finding])[0]);await flush();
 const review=component(IntegratedReview);expect(editor('improved').props.value).toBe(a);expect(review.props.validation).toBe(null);expect(review.props.actions.props.canApprove).toBe(false);expect(review.props.actions.props.canCopy).toBe(false);
});
it('ignores a validation response that becomes stale while context changes',async()=>{
 let resolve!:(value:any)=>void;hooks.api.mockImplementationOnce(()=>new Promise(r=>{resolve=r;}));
 component(IntegratedReview).props.onRestoreMeaning(meaningResolutions(a,b,[finding])[0]);await flush();
 component(ComposeContext).props.onSelect('Driver');resolve(clean);await flush();
 expect(component(IntegratedReview)).toBeUndefined();expect(editor('improved').props.value).toBe('');
});
it('keeps an unsure intention unresolved without making another request',async()=>{
 component(IntegratedReview).props.onIntentionChoice(a,2);
 const review=component(IntegratedReview);review.props.actions.props.onApprove();await review.props.actions.props.onCopy();
 expect(review.props.actions.props.canApprove).toBe(false);expect(hooks.api).not.toHaveBeenCalled();expect(hooks.copy).not.toHaveBeenCalled();
});
it('does not block approval indiscriminately for uncertain heuristic warnings',async()=>{
 hooks.api.mockResolvedValueOnce({...validation,findings:[{...finding,sourceEvidence:'not located',explanation:'Associations are ambiguous.'}]});
 component(IntegratedReview).props.actions.props.onRevalidate();await flush();
 const review=component(IntegratedReview);expect(review.props.actions.props.canApprove).toBe(true);expect(review.props.actions.props.canCopy).toBe(false);
});
it('prevents a double acceptance from starting duplicate revalidation requests',async()=>{
 let resolve!:(value:any)=>void;hooks.api.mockImplementationOnce(()=>new Promise(r=>{resolve=r;}));
 const review=component(IntegratedReview),item=meaningResolutions(a,b,[finding])[0];
 review.props.onRestoreMeaning(item);review.props.onRestoreMeaning(item);await flush();expect(hooks.api).toHaveBeenCalledTimes(1);
 resolve(clean);await flush();expect(component(IntegratedReview).props.actions.props.canCopy).toBe(false);
});
