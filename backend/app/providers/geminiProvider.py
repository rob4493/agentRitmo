"""Explicit cloud provider. Never selected as an Ollama failure fallback."""
import json
import logging
import re
from google import genai
from google.genai import types, errors
from fastapi import HTTPException
from .geminiBudget import countRequest
from .modelProvider import ProviderUnavailable, ProviderRateLimited
from ..agentInstructions import sharedEmailInstructions, semanticReviewInstructions
from ..emailSchemas import SemanticReport

logger = logging.getLogger(__name__)
usageLogger = logging.getLogger('uvicorn.error')


def safeGeminiUsageMetadata(response):
    """Aggregate counters only; never serialize the SDK response or its text."""
    usage=getattr(response,'usage_metadata',None)
    safe={}
    for name in ('prompt_token_count','candidates_token_count','thoughts_token_count','cached_content_token_count','total_token_count'):
        value=getattr(usage,name,None)
        if isinstance(value,int) and not isinstance(value,bool) and 0<=value<=1000000000:
            safe[name]=value
    return safe

def safeGeminiErrorMetadata(error):
    """Build a new allowlisted map; never serialize an SDK exception/body."""
    safe={}
    code=getattr(error,'code',None)
    if isinstance(code,int) and not isinstance(code,bool) and 100<=code<=599:safe['upstreamStatus']=code
    statuses={'UNAVAILABLE','RESOURCE_EXHAUSTED','INVALID_ARGUMENT','FAILED_PRECONDITION','PERMISSION_DENIED','UNAUTHENTICATED','NOT_FOUND','INTERNAL','DEADLINE_EXCEEDED'}
    status=getattr(error,'status',None)
    if isinstance(status,str) and status in statuses:safe['providerStatus']=status
    payload=getattr(error,'details',None)
    body=payload.get('error',{}) if isinstance(payload,dict) else {}
    if not isinstance(body,dict):body={}
    if isinstance(body.get('status'),str) and body['status'] in statuses:safe['providerStatus']=body['status']
    reasons={'MODEL_OVERLOADED','MODEL_CAPACITY_EXHAUSTED','SERVICE_UNAVAILABLE','RATE_LIMIT_EXCEEDED','QUOTA_EXCEEDED','BILLING_DISABLED','BILLING_NOT_ENABLED','API_KEY_INVALID','API_KEY_SERVICE_BLOCKED'}
    found=set()
    for detail in body.get('details',[]) if isinstance(body.get('details'),list) else []:
        if not isinstance(detail,dict):continue
        reason=detail.get('reason')
        if isinstance(reason,str) and reason in reasons:found.add(reason)
        for violation in detail.get('fieldViolations',[]) if isinstance(detail.get('fieldViolations'),list) else []:
            if isinstance(violation,dict) and isinstance(violation.get('field'),str) and violation['field'] in {'generation_config.candidate_count','generationConfig.candidateCount'}:safe['invalidParameter']='candidateCount'
    if found:safe['reasons']=sorted(found)
    response=getattr(error,'response',None)
    headers=getattr(response,'headers',None)
    value=headers.get('retry-after') if headers is not None else None
    if isinstance(value,str) and value.isascii() and value.isdecimal() and len(value)<=4 and 0<=int(value)<=3600:safe['retryAfterSeconds']=int(value)
    return safe

class GeminiProvider:
    name = 'gemini'
    isMock = False

    def __init__(self, apiKey, model):
        if not apiKey or not model or not re.fullmatch(r'(?:models/)?gemini-[a-zA-Z0-9._-]+',model):
            raise ProviderUnavailable('Gemini requires server-side GEMINI_API_KEY and a valid GEMINI_MODEL. No fallback was used.')
        self.model = model
        # Pin the Developer API host; ambient Vertex/base-URL settings must not
        # redirect keys or email content. One attempt avoids hidden retries/costs.
        self.clientOptions = dict(api_key=apiKey,vertexai=False,enterprise=False,http_options=types.HttpOptions(
            base_url='https://generativelanguage.googleapis.com',timeout=60000,
            client_args={'follow_redirects':False,'trust_env':False},
            retry_options=types.HttpRetryOptions(attempts=1)))

    def chat(self,instructions,requestData,responseFormat=None,readerDiagnostics=False):
        options={'system_instruction':instructions,'automatic_function_calling':types.AutomaticFunctionCallingConfig(disable=True)}
        # Gemini 3/4 do not support candidateCount. Omit the request field;
        # retain the exactly-one-candidate response validation below.
        if not re.match(r'^gemini-[34](?:[.-]|$)',self.model.removeprefix('models/')):
            options['candidate_count']=1
        config=types.GenerateContentConfig(**options)
        if responseFormat is not None:
            config.response_mime_type='application/json'
            config.response_json_schema=responseFormat
        budget=getattr(self,'budgetPolicy',None)
        if budget is not None:
            if self.model.removeprefix('models/')!='gemini-3.5-flash-lite':
                raise ProviderUnavailable('Model cost policy is unavailable. No inference was started.')
            config.max_output_tokens=budget.outputTokens
        contents=types.Content(role='user',parts=[types.Part(text=requestData)])
        try:
            with genai.Client(**self.clientOptions) as client:
                if budget is not None:
                    # Durable reservation already committed by GuardedGeminiProvider.
                    # Never estimate tokens from character count. Missing/invalid
                    # tokenizer metadata fails closed, with no generation/refund.
                    counted=client.models.count_tokens(model=self.model,contents=None,
                        config=types.CountTokensConfig(http_options=types.HttpOptions(extra_body={
                            'generateContentRequest':countRequest(self.model,instructions,contents,config)})))
                    tokens=counted.total_tokens
                    if type(tokens) is not int or tokens<1:raise ValueError('Invalid token count')
                    if tokens>budget.inputTokens:
                        raise HTTPException(413,'Input exceeds the protected AI token limit. Shorten the message or context before trying again.')
                response=client.models.generate_content(model=self.model,
                    contents=contents,config=config)
            # Record usage even for a response subsequently rejected by validation:
            # rejection does not establish that Google did not bill the attempt.
            usageLogger.info('geminiUsage model=%s counters=%s',self.model,json.dumps(safeGeminiUsageMetadata(response),sort_keys=True))
            candidates=response.candidates or []
            if len(candidates)!=1 or str(candidates[0].finish_reason).split('.')[-1]!='STOP':
                raise ValueError('Blocked, truncated or incomplete response')
            if response.prompt_feedback and response.prompt_feedback.block_reason not in (None,types.BlockedReason.BLOCKED_REASON_UNSPECIFIED):
                raise ValueError('Blocked prompt')
            parts=candidates[0].content.parts if candidates[0].content else []
            text=[]
            for part in parts or []:
                if part.thought:continue
                if not part.text or part.function_call or part.function_response or part.inline_data or part.executable_code or part.code_execution_result:
                    raise ValueError('Unexpected response part')
                text.append(part.text)
            content=''.join(text).strip()
            if not content or len(content)>20000 or re.search(r'</?think(?:ing)?\b',content,re.I):raise ValueError('Invalid output')
            if responseFormat is not None and not isinstance(json.loads(content),dict):raise ValueError('Expected JSON object')
            return content
        except HTTPException:
            raise
        except errors.APIError as error:
            logger.debug('geminiProviderError %s',safeGeminiErrorMetadata(error))
            if error.code==429:
                raise ProviderRateLimited('Gemini quota or rate limit reached. Try again later; no automatic retry or fallback was used.') from None
            raise ProviderUnavailable('Gemini request failed. Check server configuration, model access and service availability. No fallback was used.') from None
        except Exception:
            # SDK exceptions can embed keys, request URLs or email text. Never
            # expose/log their contents, even in development API responses.
            raise ProviderUnavailable('Gemini unavailable or returned invalid output. No fallback was used.') from None

    def improve(self,request):
        return self.chat(sharedEmailInstructions,request.model_dump_json())

    def analyzeReader(self,request):
        from ..readerAnalysis import ReaderReport,readerModelSchema
        from ..readerReference import buildReaderInstructions
        try:return ReaderReport.model_validate_json(self.chat(buildReaderInstructions(),request.model_dump_json(),readerModelSchema()))
        except ValueError:raise ProviderUnavailable('Gemini returned invalid reader-analysis JSON. No fallback was used.') from None

    def reviewMeaning(self,request):
        try:return SemanticReport.model_validate_json(self.chat(semanticReviewInstructions,request.model_dump_json(),SemanticReport.model_json_schema()))
        except ValueError:raise ProviderUnavailable('Gemini returned invalid review JSON. No fallback was used.') from None
