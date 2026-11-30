import {it,expect,vi} from 'vitest';
import type {ReactElement} from 'react';
const local=vi.hoisted(()=>({index:0,answers:{} as Record<string,number>,setIndex:vi.fn(),setAnswers:vi.fn(),calls:0}));
vi.mock('react',async load=>({...await load<typeof import('react')>(),useState:()=>local.calls++%2===0?[local.index,local.setIndex]:[local.answers,local.setAnswers]}));
import {IntentionConfirmation} from './intentionConfirmation';
import type {IntentionQuestion} from '../services/intentionQuestions';
function tree(node:unknown):ReactElement<any>[] {
 if(Array.isArray(node))return node.flatMap(tree);if(!node||typeof node!=='object'||!('props' in node))return [];
 const e=node as ReactElement<any>;return [e,...tree(e.props.children)];
}
const questions:IntentionQuestion[]=[{id:'first',question:'Keep the condition?',original:'I can help if approved.',adapted:'I will help.',choices:['Keep it','Change it',"I'm not sure"],feedback:['Keep and revalidate','Edit and revalidate','Resolve uncertainty']},{id:'second',question:'Keep the estimate?',original:'An estimated $80.',adapted:'$80.',choices:['Estimate','Definite',"I'm not sure"],feedback:['Keep estimate','Edit and revalidate','Resolve uncertainty']}];
function render(){local.calls=0;return tree(IntentionConfirmation({questions}));}
it('shows one question, maintains separate local answers, and supports changed/unresolved intentions',()=>{
 local.index=0;local.answers={};local.setAnswers.mockClear();local.setIndex.mockClear();
 let nodes=render();expect(nodes.filter(e=>e.type==='fieldset')).toHaveLength(1);expect(nodes.some(e=>e.props.children==='Keep the estimate?')).toBe(false);
 const buttons=nodes.filter(e=>e.type==='button');buttons[1].props.onClick();
 const update=local.setAnswers.mock.calls[0][0];expect(update({})).toEqual({first:1});
 local.answers=update({});nodes=render();expect(nodes.find(e=>e.props.role==='status')?.props.children).toBe('Edit and revalidate');
 local.answers={first:2};nodes=render();expect(nodes.find(e=>e.props.role==='status')?.props.children).toBe('Resolve uncertainty');
 nodes.filter(e=>e.type==='button').at(-1)!.props.onClick();expect(local.setIndex.mock.calls[0][0](0)).toBe(1);
 local.index=1;nodes=render();expect(nodes.find(e=>e.props.role==='status')?.props.children).toContain('Choose what you intend');expect(nodes.filter(e=>e.type==='button').every(e=>e.props.type==='button')).toBe(true);
});
