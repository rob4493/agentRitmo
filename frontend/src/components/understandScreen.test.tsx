import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {it,expect} from 'vitest';
import {UnderstandScreen} from './understandScreen';
import {initialReader,receiveAnalysis,editReceived} from '../services/readerState';
it('disables empty input without repeating footer privacy',()=>{
 const html=renderToStaticMarkup(<UnderstandScreen receivedEmail="" disabled={false} analyzing={false} reader={initialReader} onChange={()=>{}} onAnalyze={()=>{}}/>);
 expect(html).toContain('disabled=""');expect(html).not.toContain('Avoid including passwords');expect(html).not.toContain('aria-describedby="readerPrivacy"');expect(html).toContain('Paste the email you received');
});
it('hides stale findings and shows current errors',()=>{
 const stale=editReceived(receiveAnalysis({primaryStyle:'Driver',uncertainty:'tentative',observations:[{style:'Driver',characteristic:'actions',excerpt:'STALE EVIDENCE'}],explanation:'Old explanation',limitations:[]}));
 const html=renderToStaticMarkup(<UnderstandScreen receivedEmail="Changed" disabled={false} analyzing={false} reader={{...stale,error:'Backend unavailable'}} onChange={()=>{}} onAnalyze={()=>{}}/>);
 expect(html).not.toContain('STALE EVIDENCE');expect(html).toContain('outdated');expect(html).toContain('Backend unavailable');
});
it('shows source-grounded observations and guidance without arbitrary model prose',()=>{
 const reader=receiveAnalysis({primaryStyle:'Analytical',uncertainty:'tentative',observations:[{style:'Analytical',characteristic:'structure',excerpt:'Which version applies?',explanation:'The wording is tentatively interpreted as structured clarification.'}],explanation:'A tentative suggestion.',limitations:[]});
 const html=renderToStaticMarkup(<UnderstandScreen receivedEmail="Which version applies?" disabled={false} analyzing={false} reader={reader} onChange={()=>{}} onAnalyze={()=>{}}/>);
 expect(html).toContain('<blockquote>');
 expect(html).toContain('How to communicate with an Analytical reader');
 expect(html).not.toContain('The wording is tentatively interpreted as structured clarification.');
 expect(html).not.toContain('Evidence from the email');
 expect(html).not.toContain('Model interpretation of a verified excerpt; please review.');
});
it('retains a safe label-based fallback for an older response without explanation',()=>{
 const reader=receiveAnalysis({primaryStyle:'Driver',uncertainty:'tentative',observations:[{style:'Driver',characteristic:'actions',excerpt:'Please review.'}],explanation:'Tentative.',limitations:[]});
 const html=renderToStaticMarkup(<UnderstandScreen receivedEmail="Please review." disabled={false} analyzing={false} reader={reader} onChange={()=>{}} onAnalyze={()=>{}}/>);
 expect(html).toContain('How to communicate with a Driver reader');expect(html).toContain('specific requested actions or decisions');
});

it('does not display missing source quotations or incompatible pairings',()=>{
 const reader=receiveAnalysis({primaryStyle:'Amiable',uncertainty:'tentative',observations:[{style:'Amiable',characteristic:'empathy',excerpt:'Invented quote'},{style:'Amiable',characteristic:'actions',excerpt:'Please help.'}],explanation:'',limitations:[]});
 const html=renderToStaticMarkup(<UnderstandScreen receivedEmail="Please help." disabled={false} analyzing={false} reader={reader} onChange={()=>{}} onAnalyze={()=>{}}/>);
 expect(html).not.toContain('Invented quote');expect(html).toContain('No verified observations');expect(html).not.toContain('<blockquote>');
});
it('preserves panel order and uses only supported observations',()=>{
 const reader=receiveAnalysis({primaryStyle:'Amiable',uncertainty:'tentative',observations:[{style:'Amiable',characteristic:'empathy',excerpt:'I understand the impact.',explanationEvidence:'the impact'}],explanation:'',limitations:[]});
 const html=renderToStaticMarkup(<UnderstandScreen receivedEmail="I understand the impact." disabled={false} analyzing={false} reader={reader} onChange={()=>{}} onAnalyze={()=>{}}/>);
 const headings=['Suggested Writing Style','What to notice in this message','Writing focus for your reply','How to communicate with an Amiable reader'];
 for(let i=1;i<headings.length;i++)expect(html.indexOf(headings[i])).toBeGreaterThan(html.indexOf(headings[i-1]));
 expect(html.match(/<blockquote>/g)).toHaveLength(1);expect(html).toContain('<blockquote>the impact</blockquote>');expect(html).not.toContain('Your reviewed choice');expect(html).not.toContain('Not reviewed yet');
});

it('uses four independent completed panels and preserves every style guide',()=>{
 for(const style of ['Expressive','Amiable','Driver','Analytical'] as const){
  const reader=receiveAnalysis({primaryStyle:style,uncertainty:'tentative',observations:[],explanation:'',limitations:[]});
  const html=renderToStaticMarkup(<UnderstandScreen receivedEmail="Synthetic input" disabled={false} analyzing={false} reader={reader} onChange={()=>{}} onAnalyze={()=>{}}/>);
  expect(html.match(/readerAnalysisCard/g)).toHaveLength(4);
  expect(html).toContain(`style${style}`);expect(html).toContain('Reader guide');
  expect(html).not.toContain('panel readerResults');
 }
});

it('retains loading, mixed and inconclusive states without invented evidence',()=>{
 const loading=renderToStaticMarkup(<UnderstandScreen receivedEmail="Test" disabled={true} analyzing={true} reader={initialReader} onChange={()=>{}} onAnalyze={()=>{}}/>);
 expect(loading).toContain('aria-busy="true"');expect(loading).toContain('Examining the writing sample');expect(loading).toContain('Analyzing…');
 for(const uncertainty of ['mixed','insufficientEvidence'] as const){
  const reader=receiveAnalysis({primaryStyle:null,uncertainty,observations:[],explanation:'',limitations:[]});
  const html=renderToStaticMarkup(<UnderstandScreen receivedEmail="Test" disabled={false} analyzing={false} reader={reader} onChange={()=>{}} onAnalyze={()=>{}}/>);
  expect(html).toContain('Inconclusive');expect(html).toContain('No verified observations');expect(html).not.toContain('Reader guide');expect(html).not.toContain('<blockquote>');
 }
});
