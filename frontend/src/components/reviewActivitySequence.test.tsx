import {it,expect,vi} from 'vitest';
import type {ReactElement} from 'react';
const local=vi.hoisted(()=>({index:0,answers:{} as Record<string,number>,count:0,setIndex:vi.fn(),setAnswers:vi.fn()}));
vi.mock('react',async load=>({...await load<typeof import('react')>(),useState:()=>local.count++%2===0?[local.index,local.setIndex]:[local.answers,local.setAnswers]}));
import {ReviewActivitySequence} from './reviewActivitySequence';
import type {ReviewActivity} from '../services/reviewActivities';
const activities:ReviewActivity[]=[{id:'one',type:'wording',title:'Choose the better wording',question:'Which wording?',choices:['First','Second'],answer:1,feedback:['Consider the source.','Keep the original offer.'],courseBullet:'Offer personal commitments',takeaway:'Keep conditions intact.',example:'I can help.',practice:true},{id:'two',type:'intention',title:'Confirm your intention',question:'Keep the condition?',choices:['Keep','Change','Unsure'],answer:null,feedback:['Keep condition.','Edit and revalidate.','Intention is unresolved.'],courseBullet:'Offer personal commitments',takeaway:'Revalidate after edits.',example:'I can help if approved.',practice:false}];
function nodes(node:any):ReactElement<any>[] {if(Array.isArray(node))return node.flatMap(nodes);if(!node||typeof node!=='object'||!node.props)return [];return [node,...nodes(node.props.children)];}
function render(){local.count=0;return nodes(ReviewActivitySequence({activities}));}
it('shows one activity, keeps independent answers and gives explanatory ungraded intention feedback',()=>{
 local.index=0;local.answers={};local.setAnswers.mockClear();local.setIndex.mockClear();
 let tree=render();expect(tree.filter(e=>e.type==='fieldset')).toHaveLength(1);
 const choices=tree.filter(e=>e.type==='button');choices[1].props.onClick();local.answers=local.setAnswers.mock.calls[0][0]({});
 expect(render().find(e=>e.props.role==='status')?.props.children).toBe('Keep the original offer.');
 choices.at(-1)!.props.onClick();expect(local.setIndex.mock.calls[0][0](0)).toBe(1);
 local.index=1;tree=render();expect(tree.find(e=>e.props.role==='status')?.props.children).toContain('Choose an answer');
 tree.filter(e=>e.type==='button')[2].props.onClick();local.answers=local.setAnswers.mock.calls[1][0](local.answers);
 expect(render().find(e=>e.props.role==='status')?.props.children).toBe('Intention is unresolved.');
 expect(local.answers.one).toBe(1);expect(render().filter(e=>e.type==='button').every(e=>e.props.type==='button')).toBe(true);
});
