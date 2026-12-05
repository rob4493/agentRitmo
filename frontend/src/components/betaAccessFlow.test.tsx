import {beforeEach,expect,it,vi} from 'vitest';
import type {ReactElement} from 'react';
const local=vi.hoisted(()=>({cursor:0,values:[false,false,'synthetic-test-only',false,''] as unknown[]}));
vi.mock('react',async load=>({...await load<typeof import('react')>(),useEffect:vi.fn(),useState:()=>{
 const index=local.cursor++;return [local.values[index],(value:unknown)=>{local.values[index]=value;}];
}}));
vi.mock('../services/api',()=>({apiConfiguration:{betaEnabled:true},apiFetch:vi.fn()}));
import {apiFetch} from '../services/api';
import {getAccessCode,setAccessCode} from '../services/betaSession';
import {BetaAccess} from './betaAccess';
function nodes(node:any):ReactElement<any>[] {if(Array.isArray(node))return node.flatMap(nodes);if(!node||typeof node!=='object'||!node.props)return [];return [node,...nodes(node.props.children)];}
function render(){local.cursor=0;return nodes(BetaAccess({children:'PRIVATE DRAFT'}));}
beforeEach(()=>{local.values=[false,false,'synthetic-test-only',false,''];setAccessCode('');vi.mocked(apiFetch).mockReset();});
it.each(['gemini','ollama'])('unlocks only after verified %s health and clears the input',async provider=>{
 vi.mocked(apiFetch).mockResolvedValue({ok:true,json:async()=>({status:'ok',provider,betaAccessVerified:true})} as Response);
 await render().find(e=>e.type==='form')!.props.onSubmit({preventDefault:vi.fn()});
 expect(local.values[0]).toBe(true);expect(local.values[1]).toBe(true);expect(local.values[2]).toBe('');
 expect(getAccessCode()).toBe('synthetic-test-only');expect(apiFetch).toHaveBeenCalledTimes(1);
 render().find(e=>e.type==='button'&&e.props.children==='Lock beta access')!.props.onClick();expect(getAccessCode()).toBe('');
});
it.each([{status:401},{status:429},{status:200,provider:'mock',verified:true},{status:200,provider:'unknown',verified:true},{status:200,provider:'gemini',verified:false}])('keeps drafts gated and clears access on invalid health %#',async response=>{
 vi.mocked(apiFetch).mockResolvedValue({ok:response.status===200,status:response.status,json:async()=>({status:'ok',provider:response.provider,betaAccessVerified:response.verified})} as Response);
 await render().find(e=>e.type==='form')!.props.onSubmit({preventDefault:vi.fn()});
 expect(local.values[0]).toBe(false);expect(local.values[1]).toBe(false);expect(getAccessCode()).toBe('');expect(local.values[4]).not.toBe('');
});
