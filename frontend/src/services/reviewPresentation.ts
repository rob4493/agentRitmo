import type {Finding} from '../types/contracts';
import {exactReviewReference,isGenericWordingFinding} from './reviewComparison';

export type ReviewPurpose='material'|'uncertain'|'wording';
export interface ReviewRecord {id:string;finding:Finding;purpose:ReviewPurpose;topic:string;original:string;adapted:string;incoming:string;unique:boolean}
export interface ReviewConcern {id:string;purpose:ReviewPurpose;records:ReviewRecord[];title:string;instruction:string;original:string;adapted:string;incoming:string}
const occurrences=(text:string,quote:string)=>quote?text.split(quote).length-1:0;
const ambiguousExplanation=/associations? (?:are|is) ambiguous|match is tentative|possible corresponding passage|no close lexical match|could not be (?:located|matched)/i;

function topic(finding:Finding) {
  const words=finding.sourceEvidence+' '+finding.generatedText+' '+finding.explanation;
  if(finding.category==='senderIdentityChanged'||/sender.*(?:name|sign.?off|identity)/i.test(finding.explanation))return 'sender';
  if(/greeting|recipient (?:identity|name)|recipient.*(?:missing|changed)/i.test(finding.explanation))return 'recipient';
  if(finding.category==='incomingContextAddition')return 'authority';
  if(/condition|qualification/.test(finding.category)&&/\b(?:if|unless|subject to|provided that)\b/i.test(words))return 'action';
  if(/commitment|Action|Requirement/i.test(finding.category))return 'action';
  if(/Status|status|uncertainty|qualification|unsupportedAddition|criticalOmission/.test(finding.category)||finding.category==='sourcePassageChanged'&&!isGenericWordingFinding(finding)&&/\b(?:approved|approval|estimated|expected)\b/i.test(words)) {
    if(/\bapprov(?:al|ed|e)\b/i.test(words))return 'approval';
    if(/\bestimat(?:e|ed)\b/i.test(words))return 'estimate';
    if(/\bexpect(?:ed|s)?\b/i.test(words))return 'expectation';
    return 'status';
  }
  if(/numerical|quantity/i.test(finding.category))return 'numbers';
  if(/timing|deadline/i.test(finding.category))return 'timing';
  if(/accessibility/i.test(finding.category))return 'accessibility';
  if(/unsupported|invented/i.test(finding.category))return 'addition';
  return 'other';
}
function classify(finding:Finding,original:string,adapted:string,incoming:string,unique:boolean):ReviewPurpose {
  // Category and deterministic method do not establish interpretation quality.
  // A known generic explanation is wording coverage unless severity demands notice.
  if(isGenericWordingFinding(finding)&&finding.severity!=='error')return 'wording';
  if(ambiguousExplanation.test(finding.explanation)||!unique)return 'uncertain';
  if((original||incoming)&&adapted&&original!==adapted&&topic(finding)!=='other')return 'material';
  if(finding.category==='senderIdentityChanged'&&original&&!finding.generatedText)return 'material';
  return 'uncertain';
}
function advice(records:ReviewRecord[]) {
  const topics=new Set(records.filter(r=>r.purpose!=='wording').map(r=>r.topic));
  const words=records.map(r=>r.original+' '+r.adapted).join(' ');
  if(topics.has('sender'))return {title:'Restore the sender’s sign-off',instruction:'Confirm the intended sender name and whether it should appear in the final sign-off.'};
  if(topics.has('recipient'))return {title:'Verify the recipient',instruction:'Confirm that the greeting still addresses the intended person; the check may not recognize the revised salutation.'};
  if(topics.has('authority'))return {title:'Confirm authority for incoming information',instruction:'Confirm that you intend and are authorized to state this incoming information; context alone is not sender confirmation.'};
  if(topics.has('approval'))return {title:'Check the approval status',instruction:'Confirm whether approval is pending, granted or denied, and keep that status explicit for the intended subject.'};
  if(topics.has('estimate'))return {title:/\bexpect(?:ed|s)?\b/i.test(words)?'Preserve cost and timing qualifications':'Preserve the estimated cost',instruction:'Confirm that the cost retains its intended estimate status'+(/\bexpect(?:ed|s)?\b/i.test(words)?' and the timeline its expected status':'')+' for this subject.'};
  if(topics.has('expectation'))return {title:'Preserve the expected timeline',instruction:'Confirm that expected timing has not become a definite schedule for this subject.'};
  if(topics.has('action'))return {title:'Confirm the intended action and conditions',instruction:'Confirm what you intend to offer, request or commit to, including when the action should apply.'};
  if(topics.has('timing'))return {title:'Verify the timing',instruction:'Confirm the intended date, time and action; a correspondence or wording change may remain unresolved.'};
  if(topics.has('numbers'))return {title:'Verify quantities and their subjects',instruction:'Confirm each amount, unit and associated subject against the original; the check does not establish that a difference is an error.'};
  if(topics.has('accessibility'))return {title:'Preserve the accessibility requirement',instruction:'Confirm that the original access requirement remains explicit for the correct place or person.'};
  if(topics.has('addition'))return {title:'Confirm support for the added information',instruction:'Confirm that this statement is supported by your original information and intended commitments.'};
  if(topics.has('status'))return {title:'Confirm the intended status',instruction:'Confirm whether the information is provisional, pending or settled for the same subject.'};
  return {title:'Review an unresolved comparison',instruction:'The available evidence does not establish this correspondence. Check the full message and the detailed finding before approving.'};
}
const singleIssue=(a:string,b:string)=>![a,b].some(text=>/\b(?:and|but|while|whereas)\b|[;\n]|[.!?]\s+\S/i.test(text)||(text.match(/\d+(?:[.,]\d+)*/g)||[]).length>1);

export function reviewPresentation(findings:Finding[],original:string,adapted:string,incoming='') {
  const records:ReviewRecord[]=findings.map((finding,index)=>{
    const source=exactReviewReference(original,finding.sourceEvidence);
    const context=finding.category==='incomingContextAddition'?exactReviewReference(incoming,finding.sourceEvidence):'';
    const output=exactReviewReference(adapted,finding.generatedText);
    const unique=Boolean(source||context||output)&&(!finding.sourceEvidence||Boolean(source||context))&&(!finding.generatedText||Boolean(output))&&(!source||occurrences(original,source)===1)&&(!context||occurrences(incoming,context)===1)&&(!output||occurrences(adapted,output)===1);
    return {id:`reviewCheck${index+1}`,finding,purpose:classify(finding,source,output,context,unique),topic:topic(finding),original:source,adapted:output,incoming:context,unique};
  });
  const groups:ReviewConcern[]=[];
  for(const record of records.filter(r=>r.purpose!=='wording')) {
    // Shared exact unique evidence may identify a single action/property. With
    // compound/repeated/unknown evidence, keep independent concerns separate.
    const same=groups.find(group=>record.topic!=='other'&&record.unique&&singleIssue(record.original,record.adapted)&&group.purpose===record.purpose&&group.original===record.original&&group.adapted===record.adapted&&group.incoming===record.incoming&&group.records.every(r=>r.unique&&r.topic===record.topic));
    if(same)same.records.push(record);
    else groups.push({id:`reviewConcern${groups.length+1}`,purpose:record.purpose,records:[record],...advice([record]),original:record.original,adapted:record.adapted,incoming:record.incoming});
  }
  const wording:ReviewRecord[]=[];
  for(const record of records.filter(r=>r.purpose==='wording')) {
    // Link wording coverage only when one exact anchor identifies one group.
    // Never merge suppliers or infer identity from category/explanation text.
    const candidates=groups.filter(group=>record.unique&&((record.original&&group.original===record.original)||(record.adapted&&group.adapted===record.adapted)));
    if(candidates.length===1)candidates[0].records.push(record);else wording.push(record);
  }
  return {records,material:groups.filter(g=>g.purpose==='material'),uncertain:groups.filter(g=>g.purpose==='uncertain'),wording};
}

export function uncertainTopics(groups:ReviewConcern[]) {
  const names:Record<string,string>={sender:'sender identity',recipient:'recipient identity',authority:'sender authority',approval:'approval status',estimate:'cost qualifications',expectation:'expected timing',action:'actions and conditions',timing:'timing',numbers:'quantities and subjects',accessibility:'accessibility',addition:'source support',status:'status',other:'unresolved correspondence'};
  return [...new Set(groups.flatMap(g=>g.records.filter(r=>r.purpose!=='wording').map(r=>names[r.topic])))].join(', ');
}
