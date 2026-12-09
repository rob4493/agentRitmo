import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {expect,it,vi} from 'vitest';
vi.mock('../services/api',()=>({apiConfiguration:{betaEnabled:true,accessMode:'private'},apiFetch:vi.fn()}));
import {apiConfiguration} from '../services/api';
import {BetaAccess} from './betaAccess';

it('shows a private beta password entry before mounting draft content',()=>{
  const html=renderToStaticMarkup(<BetaAccess><div>PRIVATE DRAFT TEST MARKER</div></BetaAccess>);
  expect(html).toContain('Ritmo private beta');expect(html).toContain('type="password"');
  expect(html).not.toContain('Cloudflare');expect(html).not.toContain('Ollama');expect(html).not.toContain('PRIVATE DRAFT TEST MARKER');
  expect(html).not.toContain('localStorage');
});


it('public beta mounts the workflow directly without code entry or a lock control',()=>{
 apiConfiguration.accessMode='public';
 try {
  const html=renderToStaticMarkup(<BetaAccess><div>PUBLIC WORKFLOW MARKER</div></BetaAccess>);
  expect(html).toContain('PUBLIC WORKFLOW MARKER');expect(html).not.toContain('type="password"');expect(html).not.toContain('Lock beta access');
 } finally {apiConfiguration.accessMode='private';}
});
