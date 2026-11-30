import {it,expect} from 'vitest';
import {reviewPresentation,uncertainTopics} from './reviewPresentation';
import type {Finding} from '../types/contracts';
const check=(sourceEvidence:string,generatedText:string,category='decisionStatusChanged',explanation='A localized qualification may have changed.'):Finding=>({sourceEvidence,generatedText,category,explanation,severity:'warning',suggestedAction:'Review source meaning.',reviewMethod:'deterministic'});
const source='Cedar costs an estimated $80.',output='Cedar costs $80.';
const allRecords=(view:ReturnType<typeof reviewPresentation>)=>[...view.material.flatMap(g=>g.records),...view.uncertain.flatMap(g=>g.records),...view.wording];
it('groups an exact single-issue duplicate and its generic coverage without dropping any record',()=>{
 const item=check(source,output);const findings=[item,{...item},check(source,'','sourcePassageChanged','An original passage is missing or reworded; verify all facts, uncertainty and actions.'),check('',output,'unsupportedOrReworded','New or rewritten passage needs source verification.')];
 const view=reviewPresentation(findings,source,output);
 expect(view.material).toHaveLength(1);expect(view.material[0].title).toBe('Preserve the estimated cost');expect(view.material[0].records).toHaveLength(4);
 expect(view.records).toHaveLength(4);expect(allRecords(view).map(r=>r.finding)).toEqual(findings);expect(new Set(allRecords(view).map(r=>r.id)).size).toBe(4);
});
it('keeps supplier issues independent even when explanations and values are the same',()=>{
 const a=source+' Pine costs an estimated $80.';const b=output+' Pine costs $80.';
 const view=reviewPresentation([check(source,output),check('Pine costs an estimated $80.','Pine costs $80.')],a,b);
 expect(view.material).toHaveLength(2);expect(view.material[0].original).toBe(source);expect(view.material[1].original).toContain('Pine');
});
it('does not collapse independent marker changes sharing a compound quote',()=>{
 const a='The report costs $50 and the quote costs $60.';const b='The report costs $70 and the quote costs $80.';
 const view=reviewPresentation([check(a,b,'numericalChange'),check(a,b,'numericalChange')],a,b);
 expect(view.material).toHaveLength(2);expect(allRecords(view)).toHaveLength(2);
});
it('uses metadata and evidence to distinguish legacy category meanings',()=>{
 const meaningful=check('Hi Alex,','Hi Riley,','sourcePassageChanged','The explicitly supplied greeting recipient is missing or changed.');
 const generic=check('Hi Alex,','','sourcePassageChanged','An original passage is missing or reworded; verify all facts, uncertainty and actions.');
 const view=reviewPresentation([meaningful,generic],'Hi Alex,','Hi Riley,');
 expect(view.records[0].purpose).toBe('material');expect(view.records[1].purpose).toBe('wording');expect(view.material[0].title).toBe('Verify the recipient');expect(view.material[0].records).toHaveLength(2);
});
it.each(['ambiguous','missing','repeated','same','unknown'])('keeps %s correspondence provisional',kind=>{
 const a=kind==='repeated'?source+' '+source:source;const b=kind==='same'?source:output;
 const finding=kind==='missing'?check('Not located.',output):kind==='unknown'?check(source,output,'customCheck'):check(source,b,'decisionStatusChanged',kind==='ambiguous'?'Numerical or timing associations are ambiguous; compare the quantities, subjects and actions.':'Potential qualification concern.');
 const view=reviewPresentation([finding],a,b);
 expect(view.material).toHaveLength(0);expect(view.uncertain).toHaveLength(1);expect(allRecords(view)[0].finding).toBe(finding);
});
it('does not treat an unanchored error as ordinary wording coverage',()=>{
 const item={...check('not here','','sourcePassageChanged','An original passage is missing or reworded; verify all facts, uncertainty and actions.'),severity:'error'};
 const view=reviewPresentation([item],source,output);expect(view.uncertain).toHaveLength(1);expect(view.wording).toHaveLength(0);expect(view.records[0].finding.severity).toBe('error');
});
it('keeps consequential uncertainty noticeable without asserting an approval error',()=>{
 const item=check('','Neither is approved yet.','unsupportedAddition','A localized approval claim may be new or unsupported.');
 const view=reviewPresentation([item],'Neither platform has been approved.','Neither is approved yet.');
 expect(view.uncertain).toHaveLength(1);expect(uncertainTopics(view.uncertain)).toContain('approval status');expect(view.uncertain[0].instruction).not.toContain('was approved');
});
it('does not invent counterpart evidence for a sender omission',()=>{
 const item=check('Morgan','','senderIdentityChanged');const view=reviewPresentation([item],'Thanks,\nMorgan','Thanks,');
 expect(view.material).toHaveLength(1);expect(view.material[0].title).toBe('Restore the sender’s sign-off');expect(view.material[0].adapted).toBe('');
});
it('preserves incoming evidence as context without granting sender authority',()=>{
 const item=check('The venue is booked.','The venue is booked.','incomingContextAddition');const view=reviewPresentation([item],'I can inspect the venue.','The venue is booked.','The venue is booked.');
 expect(view.material).toHaveLength(1);expect(view.material[0].incoming).toBe(item.sourceEvidence);expect(view.material[0].original).toBe('');expect(view.material[0].instruction).toContain('context alone is not sender confirmation');
});
it('retains unmatched generic records independently of material groups',()=>{
 const generic=check('Another source.','','sourcePassageChanged','An original passage is missing or reworded; verify all facts, uncertainty and actions.');
 const view=reviewPresentation([check(source,output),generic],source+' Another source.',output);
 expect(view.material).toHaveLength(1);expect(view.wording).toHaveLength(1);expect(allRecords(view)).toHaveLength(2);
});
it('never caps independent grounded material concerns',()=>{
 const findings=Array.from({length:15},(_,i)=>check(`I can send item ${i}.`,`I will send item ${i}.`,'commitmentStrengthChanged'));
 const view=reviewPresentation(findings,findings.map(f=>f.sourceEvidence).join('\n'),findings.map(f=>f.generatedText).join('\n'));
 expect(view.material).toHaveLength(15);expect(allRecords(view)).toHaveLength(15);
});
it('does not equate different unknown concerns solely by shared quotes',()=>{
 const view=reviewPresentation([check(source,output,'newCheck','First potential concern.'),check(source,output,'newCheck','Second potential concern.')],source,output);
 expect(view.uncertain).toHaveLength(2);expect(allRecords(view)).toHaveLength(2);
});
it('leaves input metadata and evidence byte-for-byte intact',()=>{
 const findings=[check(source,output),check('missing','absent','conditionChanged')];const before=JSON.stringify(findings);
 const view=reviewPresentation(findings,source,output);expect(JSON.stringify(findings)).toBe(before);expect(allRecords(view).map(r=>r.id).sort()).toEqual(['reviewCheck1','reviewCheck2']);
});

it('does not mistake condition-check boilerplate about scope and recipient for an identity finding',()=>{
 const item=check('I can send it if interested.','I can send it if needed.','conditionChanged','A related action has a removed, added or reworded trigger or dependency. Review its condition, polarity, scope and intended recipient; this is not proof of contradiction.');
 const view=reviewPresentation([item],item.sourceEvidence,item.generatedText);expect(view.material[0].title).toBe('Confirm the intended action and conditions');expect(view.records[0].topic).toBe('action');
});
