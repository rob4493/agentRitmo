import type {Finding} from '../types/contracts';
import type {WritingStyle} from './readerState';
import {courseGuidance} from './courseGuidance';
export interface EducationalFinding {technique:string;original:string;adapted:string;transformation:string;benefit:string;courseBullet:string;qualification:string;sourceStart:number;sourceEnd:number;outputStart:number;outputEnd:number}
const normalizeLayout=(value:string)=>value.trim().replace(/\s+/g,' ');
function paragraphs(text:string) {
  let from=0;
  return text.split(/\r?\n[ \t]*\r?\n/).map(raw=>{
    const index=text.indexOf(raw,from);from=index+raw.length;
    const trim=raw.trim();const start=index+raw.indexOf(trim);
    return {text:trim,start,end:start+trim.length};
  }).filter(item=>item.text);
}
export function isGenericWordingFinding(item:Finding) {
  return item.category==='sourcePassageChanged'&&item.explanation==='An original passage is missing or reworded; verify all facts, uncertainty and actions.'||item.category==='unsupportedOrReworded'&&item.explanation==='New or rewritten passage needs source verification.';
}
function occurrences(text:string,quote:string) {
  const found:number[]=[];if(!quote)return found;
  for(let from=0;from<=text.length-quote.length;) {const at=text.indexOf(quote,from);if(at<0)break;found.push(at);from=at+1;}
  return found;
}
function overlaps(start:number,end:number,positions:number[],length:number) {return positions.some(at=>at<end&&start<at+length);}
// All offsets here are native JS UTF-16 offsets into the displayed strings.
// No Python code-point offsets are consumed or silently reinterpreted.
export function educationalComparisons(original:string,adapted:string,style:WritingStyle|null,warnings:Finding[]=[],localParagraphEvidence=false):EducationalFinding[] {
  if(!style||original===adapted)return [];
  const source=paragraphs(original),output=paragraphs(adapted),findings:EducationalFinding[]=[];
  const add=(sourceStart:number,sourceEnd:number,outputStart:number,outputEnd:number,technique:string,transformation:string,benefit:string,bullet:number)=>{
    const a=original.slice(sourceStart,sourceEnd),b=adapted.slice(outputStart,outputEnd);
    if(!a||!b||!courseGuidance(style)[bullet]||occurrences(original,a).length!==1||occurrences(adapted,b).length!==1)return;
    for(const warning of warnings.filter(item=>!isGenericWordingFinding(item))) {
      const s=occurrences(original,warning.sourceEvidence),o=occurrences(adapted,warning.generatedText);
      // An unlocated material concern cannot safely be assigned elsewhere.
      if(!s.length&&!o.length||overlaps(sourceStart,sourceEnd,s,warning.sourceEvidence.length)||overlaps(outputStart,outputEnd,o,warning.generatedText.length))return;
    }
    findings.push({technique,original:a,adapted:b,transformation,benefit,courseBullet:courseGuidance(style)[bullet],qualification:'Only the described presentation change was checked. Resolve any concerns and review the connections between statements; meaning and style fit are not independently verified.',sourceStart,sourceEnd,outputStart,outputEnd});
  };
  if(style==='Analytical'&&(localParagraphEvidence||normalizeLayout(original)===normalizeLayout(adapted)))for(const passage of source.slice(0,40)) {
    if(passage.text.length>400||findings.some(item=>item.sourceStart===passage.start))continue;
    for(let first=0;first<Math.min(40,output.length);first++) {
      for(let last=first+1;last<Math.min(40,output.length);last++) {
        const replacement=adapted.slice(output[first].start,output[last].end);
        if(replacement.length>400)break;
        if(normalizeLayout(replacement)===normalizeLayout(passage.text)) {
          add(passage.start,passage.end,output[first].start,output[last].end,'Separating existing text into paragraphs','The same word sequence is separated by additional paragraph breaks.','Separating the existing text may make it easier to scan.',0);
          break;
        }
      }
      if(findings.some(item=>item.sourceStart===passage.start))break;
    }
    if(findings.length===3)break;
  }
  // Reordering is demonstrable only for a complete, unique permutation of
  // unchanged paragraphs. No invented/omitted text is praised as organization.
  const unique=source.length>=2&&source.length<=40&&source.length===output.length&&new Set(source.map(p=>p.text)).size===source.length&&new Set(output.map(p=>p.text)).size===output.length&&source.every(p=>output.some(q=>q.text===p.text));
  if(unique)for(let index=0;index<source.length;index++) {
    const passage=source[index],at=output.findIndex(p=>p.text===passage.text);
    if(at>=index||passage.text.length>400)continue;
    const common='All paragraphs retain their exact wording; this existing paragraph appears earlier.';
    if(style==='Driver'&&/\bplease\s+(?:approve|decide|choose|select|authorize)\b/i.test(passage.text))add(passage.start,passage.end,output[at].start,output[at].end,'Moving an existing decision request earlier',common,'An earlier decision request may be easier for the reader to locate.',4);
    if(style==='Amiable'&&/\b(?:I understand|we understand|I appreciate|we appreciate)\b/i.test(passage.text))add(passage.start,passage.end,output[at].start,output[at].end,'Moving an existing acknowledgement earlier',common,'The reader may encounter your existing acknowledgement before the supporting details.',4);
    if(style==='Expressive'&&/\b(?:our vision|our goal|our aim|we aim)\b/i.test(passage.text)&&source.slice(0,index).some(p=>/\b(?:first|second|details|specifically)\b|^\d+[.)]/i.test(p.text))&&output.slice(at+1).some(p=>/\b(?:first|second|details|specifically)\b|^\d+[.)]/i.test(p.text)))add(passage.start,passage.end,output[at].start,output[at].end,'Moving the existing big picture before details',common,'The existing goal may help orient the reader before the unchanged details.',3);
    if(findings.length>=3)break;
  }
  return findings;
}
export function exactReviewReference(text:string,reference:string) {
  if(!reference)return '';
  return text.includes(reference)?reference:'';
}
// Legacy grouping replay for tests/evaluation. IntegratedReview uses reviewPresentation.
export function groupedConcerns(findings:Finding[],original:string,adapted:string,incoming='') {
  const groups=new Map<string,{original:string;adapted:string;incoming:string;findings:Finding[]}>();
  for(const [index,item] of findings.entries()) {
    if(isGenericWordingFinding(item)||item.explanation==='Numerical or timing associations are ambiguous; compare the quantities, subjects and actions.'||item.explanation==='An explicitly named subject differs in a possible corresponding passage. Verify identity and association; the match is tentative.')continue;
    const source=exactReviewReference(original,item.sourceEvidence),output=exactReviewReference(adapted,item.generatedText);
    const context=item.category==='incomingContextAddition'?exactReviewReference(incoming,item.sourceEvidence):'';
    const ambiguous=(!source&&!output&&!context)||!!source&&occurrences(original,source).length!==1||!!output&&occurrences(adapted,output).length!==1||!!context&&occurrences(incoming,context).length!==1||!!item.sourceEvidence&&!source&&!context||!!item.generatedText&&!output;
    const key=JSON.stringify([source,output,context,...(ambiguous?[index]:[])]);
    const group=groups.get(key)||{original:source,adapted:output,incoming:context,findings:[]};
    // With repeated/missing/compound evidence, identical serialized findings may
    // be independent occurrences. Explanation text alone is never an identity.
    const compound=[source,output].some(text=>/\b(?:and|but|while)\b|[;\n:]|,\s|[.!?]\s+\S/i.test(text)||(text.match(/\d+(?:[.,]\d+)*|\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\b/gi)||[]).length>1);
    if(ambiguous||compound||!group.findings.some(existing=>JSON.stringify(existing)===JSON.stringify(item)))group.findings.push(item);
    groups.set(key,group);
  }
  return [...groups.values()];
}
