export interface ReviewRequestToken {revision:number;sequence:number}

// Shared by actual async handlers and deterministic deferred-promise tests.
// Invalidation revokes commits; ownership separately allows a stale request to
// release its own busy state without releasing a newer request's lock.
export function createReviewRequestGate() {
  let revision=0,sequence=0;
  return {
    invalidate(){revision++;},
    begin():ReviewRequestToken{return {revision,sequence:++sequence};},
    snapshot():ReviewRequestToken{return {revision,sequence};},
    isCurrent(token:ReviewRequestToken){return token.revision===revision&&token.sequence===sequence;},
    owns(token:ReviewRequestToken){return token.sequence===sequence;},
  };
}
