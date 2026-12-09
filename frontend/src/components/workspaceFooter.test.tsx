import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {expect,it} from 'vitest';
import {WorkspaceFooter} from './workspaceFooter';

it('shows the exact approved privacy wording once in the shared footer',()=>{
 const html=renderToStaticMarkup(<WorkspaceFooter/>);
 const notice='Messages are processed using Google Gemini. Do not submit personal, sensitive or confidential information. Ritmo does not send emails.';
 expect(html.split(notice)).toHaveLength(2);
 expect(html).toContain('role="note"');
 expect(html).not.toMatch(/<details|<summary|Ollama|mock mode|free-tier/i);
});
