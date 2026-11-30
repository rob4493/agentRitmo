import {it,expect} from 'vitest';
import {educationalComparisons,groupedConcerns} from './reviewComparison';
import {communicationStyles} from '../components/discoverScreen';
import type {Finding} from '../types/contracts';
it('proves paragraph separation with exact evidence and a canonical course bullet',()=>{
 const source='Hi,\n\nThe pilot had 40 participants. Results are preliminary.\n\nThanks.';
 const adapted='Hi,\n\nThe pilot had 40 participants.\n\nResults are preliminary.\n\nThanks.';
 const findings=educationalComparisons(source,adapted,'Analytical');expect(findings).toHaveLength(1);
 for(const item of findings){expect(source).toContain(item.original);expect(adapted).toContain(item.adapted);expect(communicationStyles.find(style=>style.name==='Analytical')!.characteristics).toContain(item.courseBullet);}
 expect(findings[0].benefit).toContain('may');
});
it.each(['Expressive','Amiable','Driver',null] as const)('does not invent a course technique for %s',style=>expect(educationalComparisons('Hello.','Hello there.',style)).toEqual([]));
it('rejects layout claims when quantities, uncertainty or wording also changed',()=>{
 for(const changed of ['40 participants.\n\nResults are final.','41 participants.\n\nResults are preliminary.'])expect(educationalComparisons('40 participants. Results are preliminary.',changed,'Analytical')).toEqual([]);
});
it('keeps already-retained text distinct from a verified style fit',()=>expect(educationalComparisons('Same draft.','Same draft.','Analytical')).toEqual([]));
it('groups concerns sharing actual evidence without empty quote columns',()=>{
 const item={category:'conditionChanged',explanation:'Condition changed',sourceEvidence:'if needed',generatedText:'',suggestedAction:'Verify condition'} as Finding;
 const groups=groupedConcerns([item,item,{...item,category:'qualificationChanged',explanation:'Qualification changed'}],'I can help if needed.','I can help.');expect(groups).toHaveLength(1);expect(groups[0].findings).toHaveLength(2);expect(groups[0].adapted).toBe('');
});
it('caps distinct supported paragraph comparisons at three',()=>{
 const source=['A. B.','C. D.','E. F.','G. H.'].join('\n\n');const adapted=['A.','B.','C.','D.','E.','F.','G.','H.'].join('\n\n');expect(educationalComparisons(source,adapted,'Analytical')).toHaveLength(3);
});
