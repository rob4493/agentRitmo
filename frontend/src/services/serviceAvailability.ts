export const unavailableMessage='Ritmo is temporarily unavailable. Please try again shortly.';
// Allow a sleeping Render instance to wake before the existing bounded inference.
// Never automatically repeat a submitted email or inference request.
export const serviceWaitMilliseconds=120000;
export function publicFailureMessage(status:number,detail:unknown):string {
  if(status===429||status>=500)return unavailableMessage;
  return typeof detail==='string'?detail:'Request could not be completed. Please check your input.';
}
