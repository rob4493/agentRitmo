import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {it,expect} from 'vitest';
import {ReviewActions} from './reviewActions';
const noop=()=>{};
function render(approved=false,current=true,busy=false) {return renderToStaticMarkup(<ReviewActions busy={busy} approved={approved} hasValidation={current} canApprove={current&&!approved} canCopy={current&&approved} revalidating={false} onEdit={noop} onRegenerate={noop} onRevalidate={noop} onReject={noop} onApprove={noop} onCopy={noop}/>);}
it('prioritizes edit approve and copy while secondary actions remain available',()=>{
 const html=render();expect(html).toContain('Edit response');expect(html).toContain('Approve response');expect(html).toContain('disabled="">Copy approved response');const secondary=html.split('<details')[1].split('</details>')[0];expect(secondary).toContain('Regenerate');expect(secondary).toContain('Reject');expect(html.match(/primaryButton/g)).toHaveLength(1);
});
it('keeps copying disabled without exact-current approval',()=>{
 expect(render()).toContain('disabled="">Copy approved response');expect(render(true)).not.toContain('disabled="">Copy approved response');expect(render(true,false)).toContain('disabled="">Copy approved response');
});
it('surfaces revalidation when checks are stale and disables actions while busy',()=>{
 const html=render(false,false);expect(html.indexOf('Revalidate response')).toBeLessThan(html.indexOf('More review options'));expect(html).toContain('disabled="">Approve response');expect(render(false,true,true).match(/disabled=""/g)).toHaveLength(6);
});
