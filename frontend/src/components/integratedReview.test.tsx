import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {it,expect} from 'vitest';
import {IntegratedReview} from './integratedReview';
import {communicationStyles} from './discoverScreen';
import type {Finding,ValidationResult,ImprovementResult} from '../types/contracts';
const source='I can send the report.',output='I will send the report.';
const finding:Finding={category:'commitmentStrengthChanged',severity:'warning',reviewMethod:'deterministic',explanation:'Raw technical explanation',sourceEvidence:source,generatedText:output,suggestedAction:'Check'};
const validation:ValidationResult={findings:[finding],semanticStatus:'unavailable',status:'reviewRequired',limitation:'Private diagnostic limitation',changeDetails:[]};
const props={originalDraft:source,improvedDraft:output,validation,result:{isMock:false} as ImprovementResult,preservationWarnings:[],actions:<button>Approve response</button>,reviewRevision:1};
it.each(['Analytical','Amiable','Driver','Expressive'] as const)('retains one lesson and one visible activity for %s without diagnostics',style=>{
 const html=renderToStaticMarkup(<IntegratedReview {...props} targetStyle={style}/>);
 expect(html).toContain('What you learned');expect(html).toContain('Activity 1 of');expect(html.match(/<fieldset/g)).toHaveLength(1);expect(html).toContain('Course connection:');expect(html).toContain('Final review');expect(html).toContain('Approve response');
 for(const removed of ['Advanced diagnostics','Detailed preservation checks','Raw technical explanation','Private diagnostic limitation','More learning'])expect(html).not.toContain(removed);
});
it.each(communicationStyles)('keeps the dashboard modular and every approved $name guide statement',style=>{
 const html=renderToStaticMarkup(<IntegratedReview {...props} targetStyle={style.name as 'Expressive'|'Amiable'|'Driver'|'Analytical'}/>);
 expect(html.match(/reviewSupportCard/g)).toHaveLength(4);
 expect(html.match(/<fieldset/g)).toHaveLength(1);
 expect(html).toContain('reviewActivityPanel');expect(html).toContain('reviewFinalPanel');
 expect(html).toContain('aria-label="Writing focus"');expect(html).toContain('aria-label="Reader guide"');
 for(const point of style.characteristics){
  const escaped=point.replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll("'",'&#x27;');
  expect(html).toContain(`<li>${escaped}</li>`);
 }
});
it('keeps independent material concerns visible without capping them or mutating findings',()=>{
 const findings=Array.from({length:12},(_,i)=>({...finding,sourceEvidence:`I can send report ${i}.`,generatedText:`I will send report ${i}.`}));
 const frozen=JSON.stringify(findings);
 const html=renderToStaticMarkup(<IntegratedReview {...props} originalDraft={findings.map(f=>f.sourceEvidence).join('\n\n')} improvedDraft={findings.map(f=>f.generatedText).join('\n\n')} validation={{...validation,findings}}/>);
 expect(html.match(/<li>/g)).toHaveLength(1);for(const item of findings){expect(html).toContain(item.sourceEvidence);expect(html).toContain(item.generatedText);}expect(JSON.stringify(findings)).toBe(frozen);expect(html).not.toContain('Raw technical explanation');
});
it('briefly explains uncertain associations without presenting them as errors or quiz keys',()=>{
 const html=renderToStaticMarkup(<IntegratedReview {...props} validation={{...validation,findings:[{...finding,sourceEvidence:'absent'}]}} targetStyle="Driver"/>);
 expect(html).toContain('could not reliably associate');expect(html).toContain('does not establish an error');expect(html).not.toContain('Raw technical explanation');expect(html).not.toContain('Spot the difference');
});
it('removes stale personalized content and retains revalidation safeguards',()=>{
 const html=renderToStaticMarkup(<IntegratedReview {...props} validation={null} targetStyle="Amiable"/>);
 expect(html).toContain('Previous checks and approval are invalid');expect(html).not.toContain('Spot the difference');expect(html).toContain('Practice exercise');
});
it('binds activity state to exact text, style, context and existing revision',()=>{
 function key(overrides:Record<string,unknown>={}){
 const root=IntegratedReview({...props,...overrides});
 function find(node:any):string|null{if(Array.isArray(node)){for(const n of node){const found=find(n);if(found)return found;}return null;}if(!node||typeof node!=='object')return null;if(node.type?.name==='ReviewActivitySequence')return node.key;return find(node.props?.children);}
 return find(root);
 }
 const initial=key();expect(initial).toBeTruthy();
 for(const change of [{reviewRevision:2},{originalDraft:source+' More.'},{improvedDraft:output+' More.'},{targetStyle:'Driver'},{receivedEmail:'New context'},{validation:null}])expect(key(change)).not.toBe(initial);
});
it('does not expose model metadata as educational evidence',()=>{
 const html=renderToStaticMarkup(<IntegratedReview {...props} result={{...props.result,styleAdjustments:['UNSUPPORTED CLAIM']} as ImprovementResult}/>);expect(html).not.toContain('UNSUPPORTED CLAIM');
});
