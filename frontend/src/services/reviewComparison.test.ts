import type {WritingStyle} from './readerState';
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


it('rejects partial retained metrics and unrelated unchanged approval as educational pairs',async()=>{
 const {educationalEvidenceSupported}=await import('./reviewComparison');
 const a='40 started, 32 finished, 80% completed.';
 const b='Metrics:\n- Started: 40\n- Finished: 32\n- Completed: 80%';
 expect(educationalEvidenceSupported(a,b,a,'Metrics:\n- Started: 40')).toBe(false);
 const source='We could create a welcome wall. The photos are approved.';
 const output='Welcome Wall: Show the photos. The photos are approved.';
 expect(educationalEvidenceSupported(source,output,'We could create a welcome wall.','The photos are approved.')).toBe(false);
 expect(educationalEvidenceSupported('The estimated cost is $80.','The cost is $80.','The estimated cost is $80.','The cost is $80.')).toBe(true);
 expect(educationalEvidenceSupported('I can send the report if approved.','I will send the report.','I can send the report if approved.','I will send the report.')).toBe(true);
});


it('keeps saved Gemini comparisons conservative without discarding backend findings',async()=>{
 const fixtures=(await import('../../../backend/tests/fixtures/geminiEvidenceCases.json')).default;
 const {educationalLessons}=await import('./educationalLessons');
 const {reviewPresentation}=await import('./reviewPresentation');
 const {intentionQuestions}=await import('./intentionQuestions');
 for(const c of fixtures.cases) {
  const a=c.originalDraft,b=c.adaptedDraft;
  const source=c.style==='Analytical'?'We had 40 people start the pilot, and 32 finished, so that\'s an 80% completion rate (32 out of 40).':c.style==='Expressive'?"First, we could create a welcome wall with photos of our team's projects.":c.style==='Driver'?"Northstar's estimated cost is $4,800, compared with $5,200 for Summit Planning.":"I'll bring up their concerns during Thursday's team check-in so we can discuss the situation.";
  const output=c.style==='Analytical'?'Regarding the pilot metrics:\n- Participants started: 40':c.style==='Expressive'?'The communications team has approved the project photos, but the video still needs review.':c.style==='Driver'?'Key Details:\n- Cost: $4,800 (compared to $5,200 for Summit Planning).':"We want to make sure everyone feels supported, so I will bring up their concerns during Thursday's team check-in to find solutions together and minimize any effects on the team.";
  const findings=[{category:'decisionStatusChanged',severity:'warning' as const,reviewMethod:'deterministic' as const,sourceEvidence:source,generatedText:output,explanation:'Potential status change',suggestedAction:'Review'}];
  const presentation=reviewPresentation(findings,a,b);
  expect(presentation.records).toHaveLength(1);
  const questions=intentionQuestions(presentation.material,a,b);
  const lessons=educationalLessons(a,b,c.style as WritingStyle,findings);
  if(c.style==='Analytical'||c.style==='Expressive') {
   expect(questions).toHaveLength(0);
   expect(lessons.some(l=>l.type==='corrective'&&l.original===source&&l.adapted===output)).toBe(false);
  }
  if(c.style==='Driver')expect(questions.some(q=>q.question.includes('estimate'))).toBe(true);
 }
});
