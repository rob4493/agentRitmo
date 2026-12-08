import {describe,it,expect,vi,afterEach} from 'vitest';
import {initialReader,receiveAnalysis,editReceived,reviewReader,currentReaderContext,analyzeReceivedEmail} from './readerState';
import type {ReaderResult} from './readerState';
const result:ReaderResult={primaryStyle:'Driver',uncertainty:'mixed',observations:[{style:'Driver',characteristic:'actions',excerpt:'Please review.'}],explanation:'Tentative.',limitations:['Not personality.']};
afterEach(()=>vi.unstubAllGlobals());
describe('reader review state and transport',()=>{
  it('keeps the model suggestion and evidence unchanged during override',()=>{
    const state=reviewReader(receiveAnalysis(result),'Amiable');
    expect(state.result).toEqual(result);expect(state.selectedStyle).toBe('Amiable');
    expect(currentReaderContext('Current email',state)?.analysis?.observations).toEqual(result.observations);
  });
  it('allows reviewed inconclusive choice and preserves context across navigation',()=>{
    const state=reviewReader(receiveAnalysis(result),null);
    expect(currentReaderContext('Original\nemail',state)).toEqual({receivedEmail:'Original\nemail',analysis:result,selectedStyle:null});
    expect(currentReaderContext('Original\nemail',state)).toEqual(currentReaderContext('Original\nemail',state));
  });
  it('invalidates stale analysis and confirmation on input change',()=>{
    const stale=editReceived(reviewReader(receiveAnalysis(result),'Driver'));
    expect(stale.outdated).toBe(true);expect(stale.reviewed).toBe(false);expect(currentReaderContext('Changed email',stale).selectedStyle).toBeNull();
    const manual=reviewReader(stale,'Analytical');expect(manual.result).toBeNull();expect(manual.outdated).toBe(false);
    expect(currentReaderContext('Changed email',manual)?.selectedStyle).toBe('Analytical');
  });
  it('carries a tentative suggestion without marking it user reviewed',()=>{const state=receiveAnalysis(result);expect(currentReaderContext('email',state).selectedStyle).toBe('Driver');expect(state.reviewed).toBe(false);expect(state.selectedStyle).toBeNull();});
  it('sends only the received email to the dedicated endpoint',async()=>{
    const fetchMock=vi.fn().mockResolvedValue({ok:true,json:async()=>result});vi.stubGlobal('fetch',fetchMock);
    expect(await analyzeReceivedEmail('Email\nparagraph')).toEqual(result);
    expect(fetchMock.mock.calls[0][0]).toBe('/api/readerAnalysis');expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({receivedEmail:'Email\nparagraph'});
  });
  it('reports backend failure without fabricating analysis',async()=>{
    vi.stubGlobal('fetch',vi.fn().mockResolvedValue({ok:false,status:503,json:async()=>({detail:'Ollama unavailable'})}));
    await expect(analyzeReceivedEmail('email')).rejects.toThrow('Ritmo is temporarily unavailable. Please try again shortly.');
  });
});
it('rejects malformed backend output',async()=>{
 vi.stubGlobal('fetch',vi.fn().mockResolvedValue({ok:true,json:async()=>({})}));
 await expect(analyzeReceivedEmail('email')).rejects.toThrow('invalid analysis');
});
it('aborts a timed-out request without returning a result',async()=>{
 vi.useFakeTimers();
 vi.stubGlobal('fetch',vi.fn((_url,options)=>new Promise((_resolve,reject)=>options.signal.addEventListener('abort',()=>reject(new Error('aborted'))))));
 const pending=expect(analyzeReceivedEmail('email')).rejects.toThrow('Ritmo is temporarily unavailable. Please try again shortly.');
 await vi.advanceTimersByTimeAsync(120000);await pending;vi.useRealTimers();
});
it('explains an unreachable local backend',async()=>{
 vi.stubGlobal('fetch',vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));
 await expect(analyzeReceivedEmail('email')).rejects.toThrow('Ritmo is temporarily unavailable. Please try again shortly.');
});

it('allows no-analysis and inconclusive handoff without a target style',()=>{expect(currentReaderContext('email',initialReader).selectedStyle).toBeNull();expect(currentReaderContext('email',receiveAnalysis({...result,primaryStyle:null})).selectedStyle).toBeNull();});

it.each(['Expressive','Amiable','Driver','Analytical'] as const)('transfers %s while keeping manual provenance separate',style=>{
 const state=receiveAnalysis({...result,primaryStyle:style});
 expect(currentReaderContext('Exact\nemail',state)).toEqual({receivedEmail:'Exact\nemail',analysis:state.result,selectedStyle:style});
 expect(state.reviewed).toBe(false);expect(state.selectedStyle).toBeNull();
 const cleared=reviewReader(state,null);expect(currentReaderContext('Exact\nemail',cleared).selectedStyle).toBeNull();expect(cleared.reviewed).toBe(true);
});
