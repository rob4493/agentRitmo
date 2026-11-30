import {it,expect,vi} from 'vitest';
import type {ReactElement} from 'react';
const local=vi.hoisted(()=>({answer:null as number|null,setAnswer:vi.fn()}));
vi.mock('react',async load=>({...await load<typeof import('react')>(),useState:()=>[local.answer,local.setAnswer]}));
import {LearningActivity} from './learningActivity';
import type {LearningCheck} from '../services/learningCheck';
const activity:LearningCheck={general:false,question:'Which skill?',choices:['Unsupported certainty','Explicit reasoning'],answer:1,feedback:'A reason helps the reader evaluate the conclusion.'};
function elements(node:unknown):ReactElement<any>[] {
 if(Array.isArray(node))return node.flatMap(elements);
 if(!node||typeof node!=='object'||!('props' in node))return [];
 const element=node as ReactElement<any>;return [element,...elements(element.props.children)];
}
it('answer buttons update only local activity state and give immediate feedback',()=>{
 local.answer=null;local.setAnswer.mockClear();
 let tree=elements(LearningActivity({activity}));
 const buttons=tree.filter(e=>e.type==='button');expect(buttons).toHaveLength(2);
 expect(buttons.every(e=>e.props.type==='button')).toBe(true);
 buttons[0].props.onClick();expect(local.setAnswer).toHaveBeenCalledWith(0);
 local.answer=0;tree=elements(LearningActivity({activity}));
 expect(tree.find(e=>e.props.role==='status')?.props.children).toBe('Consider this: '+activity.feedback);
 buttons[1].props.onClick();expect(local.setAnswer).toHaveBeenLastCalledWith(1);
 local.answer=1;tree=elements(LearningActivity({activity}));
 expect(tree.find(e=>e.props.role==='status')?.props.children).toBe('Yes. '+activity.feedback);
 expect(tree.filter(e=>e.type==='button').map(e=>e.props['aria-pressed'])).toEqual([false,true]);
});
