import reference from '../../../backend/app/references/composeStyleGuidance.json';

// The same immutable course source supplies generation and visible guidance.
// Membership establishes attribution only, never educational effectiveness.
export function courseGuidance(style:string|null):string[] {
  return reference.styles.find(item=>item.style===style)?.guidance||[];
}
