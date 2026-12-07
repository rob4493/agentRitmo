import {it,expect,vi} from 'vitest';
import type {ReactElement} from 'react';
const local=vi.hoisted(()=>({index:0,answers:{} as Record<string,number>,count:0,setIndex:vi.fn(),setAnswers:vi.fn()}));
vi.mock('react',async load=>({...await load<typeof import('react')>(),useState:()=>local.count++%2===0?[local.index,local.setIndex]:[local.answers,local.setAnswers]}));
import {ReviewActivitySequence} from './reviewActivitySequence';
import type {ReviewActivity} from '../services/reviewActivities';
const activities:ReviewActivity[]=[{id:'one',type:'wording',title:'Choose the better wording',question:'Which wording?',choices:['First','Second'],answer:1,feedback:['Consider the source.','Keep the original offer.'],courseBullet:'Offer personal commitments',takeaway:'Keep conditions intact.',example:'I can help.',practice:true},{id:'two',type:'intention',title:'Confirm your intention',question:'Keep the condition?',choices:['Keep','Change','Unsure'],answer:null,feedback:['Keep condition.','Edit and revalidate.','Intention is unresolved.'],courseBullet:'Offer personal commitments',takeaway:'Revalidate after edits.',example:'I can help if approved.',practice:false}];
function nodes(node:any):ReactElement<any>[] {if(Array.isArray(node))return node.flatMap(nodes);if(!node||typeof node!=='object'||!node.props)return [];return [node,...nodes(node.props.children)];}
function render(){local.count=0;return nodes(ReviewActivitySequence({activities}));}
it('keeps complete long choices outside concise described controls without changing answer indices',()=>{
 const choices=['I can prepare the complete briefing for the department by Friday if management agrees. The offer remains dependent on that approval.','I will prepare the complete briefing for the department by Friday. Management approval is no longer required.','I am not sure yet.'];
 const activity={...activities[1],id:'longConfirmation',choices};
 const onIntentionChoice=vi.fn();local.index=0;local.answers={};local.count=0;
 const tree=nodes(ReviewActivitySequence({activities:[activity],onIntentionChoice}));
 const buttons=tree.filter(e=>e.type==='button');
 expect(buttons.slice(0,3).map(e=>e.props.children)).toEqual(['Choose option 1','Choose option 2','Choose option 3']);
 choices.forEach((choice,i)=>expect(tree.find(e=>e.props.id===buttons[i].props['aria-describedby'])?.props.children).toContain(choice));
 buttons[2].props.onClick();expect(onIntentionChoice).toHaveBeenCalledWith(activity,2);
});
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


it('requires an explicit restore click after the ungraded intention answer',async()=>{
 const {meaningResolutions,resolutionActivity}=await import('../services/meaningResolution');
 const a='I can send the report.',b='I will send the report.';
 const issue=meaningResolutions(a,b,[{category:'commitmentStrengthChanged',severity:'warning',reviewMethod:'deterministic',sourceEvidence:a,generatedText:b,explanation:'Potential change',suggestedAction:'Review'}])[0];
 const onRestore=vi.fn(),onIntentionChoice=vi.fn();
 local.index=0;local.answers={};local.setAnswers.mockClear();
 function show(){local.count=0;return nodes(ReviewActivitySequence({activities:[resolutionActivity(issue,'Driver')],resolutions:[issue],onRestore,onIntentionChoice}));}
 let tree=show();expect(tree.some(e=>e.props.children==='Use original wording and revalidate')).toBe(false);
 tree.filter(e=>e.type==='button')[0].props.onClick();local.answers=local.setAnswers.mock.calls[0][0]({});
 expect(onIntentionChoice).toHaveBeenCalledTimes(1);expect(onRestore).not.toHaveBeenCalled();
 tree=show();tree.find(e=>e.props.children==='Use original wording and revalidate')!.props.onClick();
 expect(onRestore).toHaveBeenCalledWith(issue);
});
it('does not offer restoration for unresolved or changed intentions',async()=>{
 const {meaningResolutions,resolutionActivity}=await import('../services/meaningResolution');
 const a='I can send the report.',b='I will send the report.';
 const issue=meaningResolutions(a,b,[{category:'commitmentStrengthChanged',severity:'warning',reviewMethod:'deterministic',sourceEvidence:a,generatedText:b,explanation:'Potential change',suggestedAction:'Review'}])[0];
 const activity=resolutionActivity(issue,'Analytical');local.index=0;
 for(const answer of [1,2]){local.answers={[activity.id]:answer};local.count=0;const tree=nodes(ReviewActivitySequence({activities:[activity],resolutions:[issue],onRestore:vi.fn(),onEditSource:vi.fn()}));expect(tree.some(e=>e.props.children==='Use original wording and revalidate')).toBe(false);}
});
