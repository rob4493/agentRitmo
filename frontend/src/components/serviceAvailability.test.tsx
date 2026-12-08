import React from 'react';
import {expect,it} from 'vitest';
import {renderToStaticMarkup} from 'react-dom/server';
import {BackendHealthCheck,MaintenanceNotice} from './serviceAvailability';

it('renders no public connectivity control or diagnostic information',()=>{
 expect(renderToStaticMarkup(<BackendHealthCheck/>)).toBe('');
});
it('shows maintenance only when explicitly configured',()=>{
 for(const message of ['', '   '])expect(renderToStaticMarkup(<MaintenanceNotice message={message}/>)).toBe('');
 const html=renderToStaticMarkup(<MaintenanceNotice message="Scheduled maintenance: please return shortly."/>);
 expect(html).toContain('Scheduled maintenance: please return shortly.');
 expect(html).toContain('role="status"');
});
