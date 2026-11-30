import {it,expect} from 'vitest';
import {educationalComparisons,groupedConcerns,exactReviewReference} from './reviewComparison';
import {courseGuidance} from './courseGuidance';
import {communicationStyles} from '../components/discoverScreen';
import type {Finding} from '../types/contracts';
const warning=(sourceEvidence:string,generatedText:string,category='commitmentStrengthChanged'):Finding=>({sourceEvidence,generatedText,category,severity:'warning',explanation:'Review this possible change.',suggestedAction:'Verify source meaning.',reviewMethod:'deterministic'});

it('uses all 29 canonical course bullets without edits',()=>{
 expect(communicationStyles.flatMap(s=>s.characteristics)).toHaveLength(29);
 for(const style of communicationStyles)expect(style.characteristics).toEqual(courseGuidance(style.name));
});
it.each([
 ['Driver','The budget is preliminary.\n\nPlease approve the supplier selection.','Please approve the supplier selection.\n\nThe budget is preliminary.','State specific action required of decision maker'],
 ['Amiable','The move starts Monday.\n\nI understand the travel concerns.','I understand the travel concerns.\n\nThe move starts Monday.','Be friendly, warm, cooperative and patient'],
 ['Expressive','First, show the two prototypes.\n\nOur vision is a welcoming exhibition.','Our vision is a welcoming exhibition.\n\nFirst, show the two prototypes.','Paint the big picture / vision before going into detail'],
] as const)('attributes only an observable retained-paragraph move for %s',(style,source,output,bullet)=>{
 const findings=educationalComparisons(source,output,style);expect(findings).toHaveLength(1);expect(findings[0].courseBullet).toBe(bullet);
 for(const item of findings){expect(source.slice(item.sourceStart,item.sourceEnd)).toBe(item.original);expect(output.slice(item.outputStart,item.outputEnd)).toBe(item.adapted);expect(item.benefit).toContain('may');}
});
it('rejects wrong passage association, repeated text and nonselected style attribution',()=>{
 expect(educationalComparisons('The cost is preliminary.\n\nPlease approve the supplier.','Please approve the supplier.\n\nThe cost is final.','Driver')).toEqual([]);
 expect(educationalComparisons('First, show it.\n\nOur vision is a welcome.','Our vision is a welcome.\n\nFirst, show it.','Driver')).toEqual([]);
 expect(educationalComparisons('A. B.\n\nA. B.','A.\n\nB.\n\nA.\n\nB.','Analytical')).toEqual([]);
});
it('preserves exact native UTF-16 evidence positions with Unicode and CRLF',()=>{
 const source='Hi 🥁,\r\n\r\nCafé results are preliminary. The turbine remains offline.';
 const output='Hi 🥁,\r\n\r\nCafé results are preliminary.\r\n\r\nThe turbine remains offline.';
 const [item]=educationalComparisons(source,output,'Analytical');expect(item).toBeDefined();expect(source.slice(item.sourceStart,item.sourceEnd)).toBe(item.original);expect(output.slice(item.outputStart,item.outputEnd)).toBe(item.adapted);
 expect(item.sourceStart).toBe(source.indexOf('Café'));expect(item.sourceStart).not.toBe(Array.from(source.slice(0,item.sourceStart)).length);
});
it.each(['numericalChange','conditionChanged','unsupportedCommitment','inventedPraise','accessibilityChanged','decisionStatusChanged'])('does not praise changes overlapping %s',category=>{
 const source='The cost is estimated. We may send the quote.';const output='The cost is estimated.\n\nWe may send the quote.';
 expect(educationalComparisons(source,output,'Analytical',[warning('We may send the quote.','We may send the quote.',category)])).toEqual([]);
});
it('does not treat an unlocated material check as safely unrelated',()=>expect(educationalComparisons('A. B.','A.\n\nB.','Analytical',[warning('not in source','absent')])).toEqual([]));
it('rejects invented excitement, removed qualifications and lost material facts',()=>{
 for(const [source,output,style] of [
  ['Our vision is practical.\n\nFirst, show it.','Our amazing vision is practical!\n\nFirst, show it.','Expressive'],
  ['The cost is estimated.\n\nPlease approve the supplier.','Please approve the supplier.\n\nThe cost is definite.','Driver'],
  ['Access requires a ramp.\n\nPlease approve the venue.','Please approve the venue.','Driver'],
 ] as const)expect(educationalComparisons(source,output,style)).toEqual([]);
});
it('does not use fabricated or case-altered references as exact evidence',()=>{
 expect(exactReviewReference('Five employees joined.','five employees joined.')).toBe('');
 expect(exactReviewReference('Real source.','Not a source.')).toBe('');
});
it('preserves repeated independent findings even with identical explanations',()=>{
 const source='I can send it if needed.\nI can send it if needed.';const output='I can send it.\nI can send it.';
 const item=warning('I can send it if needed.','I can send it.','conditionChanged');
 expect(groupedConcerns([item,{...item}],source,output)).toHaveLength(2);
 expect(groupedConcerns([warning('missing',''),warning('other missing','')],source,output)).toHaveLength(2);
});
it('retains compound same-evidence issues and handles missing output without inventing it',()=>{
 const item=warning('Report on Monday and quote on Friday.','Report on Friday and quote on Monday.','timingChanged');
 const groups=groupedConcerns([item,{...item}],item.sourceEvidence,item.generatedText);expect(groups[0].findings).toHaveLength(2);
 const [omission]=groupedConcerns([warning('A ramp is required.','', 'accessibilityChanged')],'A ramp is required.','Welcome.');expect(omission.original).toBe('A ramp is required.');expect(omission.adapted).toBe('');
});
it('retains independent marker changes sharing a simple-looking range quotation',()=>{
 const item=warning('The range is $5 to $6.','The range is $7 to $8.','numericalChange');
 expect(groupedConcerns([item,{...item}],item.sourceEvidence,item.generatedText)[0].findings).toHaveLength(2);
});
it('keeps recipient identity review visible even under the legacy wording category',()=>{
 const item={...warning('Hi Alex,','Hi Sarah,','sourcePassageChanged'),explanation:'The explicitly supplied greeting recipient is missing or changed.'};
 expect(groupedConcerns([item],'Hi Alex,','Hi Sarah,')).toHaveLength(1);
});
it('separates incoming context from original sender authority',()=>{
 const item=warning('We booked the venue.','The venue is booked.','incomingContextAddition');
 const [group]=groupedConcerns([item],'I can review it.','The venue is booked.','We booked the venue.');expect(group.original).toBe('');expect(group.incoming).toBe('We booked the venue.');
});
