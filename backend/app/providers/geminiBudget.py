"""Reviewed text-only cost bounds, opt-in for funded hosted admission.

Standard gemini-3.5-flash-lite rates reviewed 2026-12-07: $0.30/M input,
$2.50/M generated tokens (including thinking). No tools, cache storage,
priority service, multiple candidates or automatic retries are enabled.
Changing model/rates requires a new review, not silent reuse of these bounds.
"""
from dataclasses import dataclass
from fastapi import HTTPException


@dataclass(frozen=True)
class GeminiBudget:
    inputTokens: int
    outputTokens: int
    reservationMicros: int


def endpointBudget(path):
    if path=='/api/readerAnalysis':return GeminiBudget(10000,2048,10000)
    if path in {'/api/adaptResponse','/api/improve','/api/review'}:
        return GeminiBudget(20000,4096,20000)
    raise HTTPException(503,'Inference cost policy is unavailable; no inference was started.')


def countRequest(model,instructions,contents,config):
    # Count the COMPLETE request, including system instructions and JSON schema.
    # The SDK count_tokens generation_config field is Vertex-only. Developer
    # API supports GenerateContentRequest via documented HttpOptions.extra_body.
    generation={'maxOutputTokens':config.max_output_tokens}
    if config.response_json_schema is not None:
        generation.update(responseMimeType=config.response_mime_type,responseJsonSchema=config.response_json_schema)
    return {'model':'models/'+model.removeprefix('models/'),
        'contents':[contents.model_dump(mode='json',by_alias=True,exclude_none=True)],
        'systemInstruction':{'role':'user','parts':[{'text':instructions}]},
        'generationConfig':generation}
