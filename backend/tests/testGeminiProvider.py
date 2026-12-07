"""Synthetic SDK stubs only. No API key or cloud request is used."""
import json
from unittest.mock import MagicMock
from threading import BoundedSemaphore
import pytest
import httpx
from google import genai
from google.genai import types,errors
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.main import createApp,getProvider
from app.providers.geminiProvider import GeminiProvider
from app.providers.ollamaProvider import OllamaProvider
from app.providers.mockProvider import MockProvider
from app.providers.modelProvider import ProviderUnavailable,ProviderRateLimited
from app.emailSchemas import EmailRequest,ValidationRequest,SemanticReport
from app.composeAdaptation import ComposeRequest,ComposeReport,adaptResponse,composeInstructions
from app.readerAnalysis import ReaderRequest,readerModelSchema,analyzeReader
from app.readerReference import buildReaderInstructions
from app.agentInstructions import sharedEmailInstructions,semanticReviewInstructions
from app.betaSecurity import GuardedGeminiProvider

model='gemini-3.8-flash'
draft='The prototype has three panels.'

def response(text=draft,finish='STOP',**part):
 return types.GenerateContentResponse(candidates=[types.Candidate(finish_reason=finish,content=types.Content(role='model',parts=[types.Part(text=text,**part)]))])

@pytest.fixture
def sdk(monkeypatch):
 factory=MagicMock();client=factory.return_value.__enter__.return_value
 client.models.generate_content.return_value=response()
 monkeypatch.setattr('app.providers.geminiProvider.genai.Client',factory)
 return factory,client

def provider():return GeminiProvider('synthetic-test-only',model)


def testUsageDiagnosticsOnlyContainAllowlistedCounters(sdk,caplog):
 from types import SimpleNamespace
 from app.providers.geminiProvider import safeGeminiUsageMetadata
 metadata=SimpleNamespace(prompt_token_count=120,candidates_token_count=45,thoughts_token_count=10,cached_content_token_count=True,total_token_count='private payload',secret='synthetic-secret')
 assert safeGeminiUsageMetadata(SimpleNamespace(usage_metadata=metadata))=={'prompt_token_count':120,'candidates_token_count':45,'thoughts_token_count':10}
 factory,client=sdk
 client.models.generate_content.return_value=response('SYNTHETIC PRIVATE RESPONSE').model_copy(update={'usage_metadata':types.GenerateContentResponseUsageMetadata(prompt_token_count=120,candidates_token_count=45,total_token_count=165)})
 with caplog.at_level('INFO',logger='uvicorn.error'):
  assert provider().chat('SYNTHETIC PRIVATE PROMPT','SYNTHETIC PRIVATE INPUT')=='SYNTHETIC PRIVATE RESPONSE'
 assert '"total_token_count": 165' in caplog.text
 for text in ('synthetic-test-only','SYNTHETIC PRIVATE RESPONSE','SYNTHETIC PRIVATE PROMPT','SYNTHETIC PRIVATE INPUT'):
  assert text not in caplog.text
 assert client.models.generate_content.call_count==1

def testExplicitSelectionAndMissingConfiguration(monkeypatch):
 monkeypatch.delenv('COMMUNICATION_PROVIDER',raising=False);assert isinstance(getProvider(),MockProvider)
 monkeypatch.setenv('COMMUNICATION_PROVIDER','ollama');assert isinstance(getProvider(),OllamaProvider)
 monkeypatch.setenv('COMMUNICATION_PROVIDER','gemini');monkeypatch.delenv('GEMINI_API_KEY',raising=False)
 with pytest.raises(ProviderUnavailable):getProvider()
 monkeypatch.setenv('GEMINI_API_KEY','synthetic-test-only');monkeypatch.setenv('GEMINI_MODEL',model);assert isinstance(getProvider(),GeminiProvider)
 monkeypatch.delenv('GEMINI_MODEL');
 with pytest.raises(ProviderUnavailable):getProvider()

def testExactTrustedAndUntrustedSeparationAndNoAutomaticRetries(sdk):
 factory,client=sdk;request=EmailRequest(originalDraft=draft,audience={"group":"Reader"})
 assert provider().improve(request)==draft
 options=factory.call_args.kwargs
 assert options['api_key']=='synthetic-test-only' and options['vertexai'] is False
 assert options['http_options'].retry_options.attempts==1 and options['http_options'].timeout==60000
 assert options['http_options'].client_args=={'follow_redirects':False,'trust_env':False}
 args=client.models.generate_content.call_args.kwargs
 assert args['config'].system_instruction==sharedEmailInstructions
 assert args['contents'].role=='user' and args['contents'].parts[0].text==request.model_dump_json()
 assert client.models.generate_content.call_count==1

def testComposeKeepsExistingSchemaPromptAndValidator(sdk):
 factory,client=sdk
 client.models.generate_content.return_value=response(json.dumps({'adaptedDraft':draft,'styleAdjustments':[]}))
 request=ComposeRequest(originalDraft=draft,audience={'group':'Reader'},targetStyle='Analytical')
 result=adaptResponse(request,provider())
 args=client.models.generate_content.call_args.kwargs
 assert args['config'].response_json_schema==ComposeReport.model_json_schema()
 assert args['config'].system_instruction==composeInstructions('Analytical')
 assert result.provider=='gemini' and not result.isMock and result.improvedDraft==draft
 assert result.validation.status!='approved'

def testReaderKeepsReferenceSchemaAndExactEvidenceValidation(sdk):
 _,client=sdk
 client.models.generate_content.return_value=response(json.dumps({'primaryStyle':'Amiable','uncertainty':'tentative','observations':[{'style':'Amiable','characteristic':'empathy','excerpt':'Not in the email.'}]}))
 result=analyzeReader(ReaderRequest(receivedEmail=draft),provider())
 args=client.models.generate_content.call_args.kwargs
 assert args['config'].system_instruction==buildReaderInstructions() and args['config'].response_json_schema==readerModelSchema()
 assert result.primaryStyle is None and not result.observations

def testOptionalReviewUsesSamePromptAndSchema(sdk):
 _,client=sdk;client.models.generate_content.return_value=response(json.dumps({'findings':[],'limitations':[]}))
 provider().reviewMeaning(ValidationRequest(originalDraft=draft,improvedDraft=draft))
 args=client.models.generate_content.call_args.kwargs
 assert args['config'].system_instruction==semanticReviewInstructions and args['config'].response_json_schema==SemanticReport.model_json_schema()

@pytest.mark.parametrize('wire',[response('',finish='STOP'),response('partial',finish='MAX_TOKENS'),response('blocked',finish='SAFETY'),response('text',function_call=types.FunctionCall(name='bad')),response('<think>hidden</think>'),response('x'*20001),types.GenerateContentResponse()])
def testInvalidBlockedTruncatedAndToolResponsesFailClosed(sdk,wire):
 _,client=sdk;client.models.generate_content.return_value=wire
 with pytest.raises(ProviderUnavailable):provider().chat('system','synthetic')

@pytest.mark.parametrize('text',['not json','[]','{"adaptedDraft":"ok","extra":true}'])
def testInvalidStructuredOutputIsRejected(sdk,text):
 _,client=sdk;client.models.generate_content.return_value=response(text)
 with pytest.raises(ProviderUnavailable):adaptResponse(ComposeRequest(originalDraft=draft,audience={'group':'Reader'},targetStyle='Driver'),provider())

@pytest.mark.parametrize('code',[400,401,403,404,429,500])
def testSafeErrorsNoSecretOrDraftLeakAndNoRetries(sdk,code):
 _,client=sdk;client.models.generate_content.side_effect=errors.ClientError(code,{'error':{'message':'sensitive-key synthetic email body'}})
 with pytest.raises(ProviderRateLimited if code==429 else ProviderUnavailable) as error:provider().chat('trusted','synthetic')
 assert 'sensitive-key' not in str(error.value) and 'email body' not in str(error.value)
 assert client.models.generate_content.call_count==1

def testTimeoutSanitized(sdk):
 _,client=sdk;client.models.generate_content.side_effect=TimeoutError('sensitive-key')
 with pytest.raises(ProviderUnavailable,match='Gemini unavailable'):provider().chat('trusted','synthetic')

def testRateLimitApiMapping(sdk,monkeypatch):
 monkeypatch.setenv('COMMUNICATION_PROVIDER','gemini');monkeypatch.setenv('GEMINI_API_KEY','synthetic-test-only');monkeypatch.setenv('GEMINI_MODEL',model)
 _,client=sdk;client.models.generate_content.side_effect=errors.ClientError(429,{'error':{'message':'private'}})
 with TestClient(createApp()) as api:
  result=api.post('/api/improve',json={'originalDraft':draft,'audience':{'group':'Reader'}})
 assert result.status_code==429 and result.headers['retry-after']=='60' and 'private' not in result.text

def testBetaCloudSlotHeldAndReleased(sdk):
 control=MagicMock();control.inference=BoundedSemaphore(1)
 p=GuardedGeminiProvider('synthetic-test-only',model,control)
 control.inference.acquire()
 with pytest.raises(HTTPException) as error:p.chat('trusted','synthetic')
 assert error.value.status_code==503
 control.inference.release();assert p.chat('trusted','synthetic')==draft
 assert control.inference.acquire(blocking=False);control.inference.release()
 _,client=sdk;client.models.generate_content.side_effect=TimeoutError()
 with pytest.raises(ProviderUnavailable):p.chat('trusted','synthetic')
 assert control.inference.acquire(blocking=False);control.inference.release()

@pytest.mark.parametrize('schema',[ComposeReport.model_json_schema(),readerModelSchema(),SemanticReport.model_json_schema()])
def testActualSdkSerializesExistingJsonSchemaWithoutNetwork(schema):
 captured=[]
 def respond(request):
  captured.append(json.loads(request.content))
  return httpx.Response(200,json={'candidates':[{'finishReason':'STOP','content':{'role':'model','parts':[{'text':'{"adaptedDraft":"The prototype has three panels.","styleAdjustments":[]}'}]}}]})
 p=provider();http=httpx.Client(transport=httpx.MockTransport(respond))
 p.clientOptions['http_options'].httpx_client=http
 try:
  p.chat('EXACT TRUSTED SYSTEM','EXACT UNTRUSTED JSON',schema)
 finally:http.close()
 assert captured[0]['systemInstruction']['parts'][0]['text']=='EXACT TRUSTED SYSTEM'
 assert captured[0]['contents'][0]['parts'][0]['text']=='EXACT UNTRUSTED JSON'
 assert captured[0]['generationConfig']['responseJsonSchema']==schema


def testReasoningPartsAreExcludedRatherThanDisplayed(sdk):
 _,client=sdk
 client.models.generate_content.return_value=types.GenerateContentResponse(candidates=[types.Candidate(finish_reason='STOP',content=types.Content(role='model',parts=[types.Part(text='private reasoning',thought=True),types.Part(text=draft)]))])
 assert provider().chat('trusted','synthetic')==draft

def testPromptBlockRejectedEvenWithCandidate(sdk):
 _,client=sdk
 wire=response();wire.prompt_feedback=types.GenerateContentResponsePromptFeedback(block_reason=types.BlockedReason.SAFETY)
 client.models.generate_content.return_value=wire
 with pytest.raises(ProviderUnavailable):provider().chat('trusted','synthetic')

@pytest.mark.parametrize('path,body',[('/api/adaptResponse',{'originalDraft':draft,'targetStyle':'Analytical','audience':{'group':'Reader'}}),('/api/readerAnalysis',{'receivedEmail':draft})])
def testCloudRateLimitMappingForStructuredPaths(sdk,monkeypatch,path,body):
 monkeypatch.setenv('COMMUNICATION_PROVIDER','gemini');monkeypatch.setenv('GEMINI_API_KEY','synthetic-test-only');monkeypatch.setenv('GEMINI_MODEL',model)
 _,client=sdk;client.models.generate_content.side_effect=errors.ClientError(429,{'error':{'message':'private'}})
 with TestClient(createApp()) as api:result=api.post(path,json=body)
 assert result.status_code==429 and result.headers['retry-after']=='60' and 'private' not in result.text

def testMissingKeyReturnsSafeConfigurationErrorWithoutSdkCall(sdk,monkeypatch):
 monkeypatch.setenv('COMMUNICATION_PROVIDER','gemini');monkeypatch.delenv('GEMINI_API_KEY',raising=False);monkeypatch.setenv('GEMINI_MODEL',model)
 factory,_=sdk
 with TestClient(createApp()) as api:result=api.post('/api/improve',json={'originalDraft':draft,'audience':{'group':'Reader'}})
 assert result.status_code==503 and 'GEMINI_API_KEY' in result.text
 factory.assert_not_called()

def testMetadataOnlyModelListingDoesNotGenerate(sdk,monkeypatch,capsys):
 from app.geminiModels import main
 monkeypatch.setenv('GEMINI_API_KEY','synthetic-test-only');_,client=sdk
 client.models.list.return_value=[types.Model(name='models/'+model,supported_actions=['generateContent']),types.Model(name='models/not-text',supported_actions=['embedContent'])]
 main();assert capsys.readouterr().out=='models/'+model+'\n';client.models.generate_content.assert_not_called()


def testAllowlistedErrorMetadataNeverLeaksRawErrorContent(caplog):
 from app.providers.geminiProvider import safeGeminiErrorMetadata
 error=errors.ServerError(503,{'error':{'code':503,'status':'UNAVAILABLE','message':'sensitive-key private prompt and email','details':[{'reason':'MODEL_OVERLOADED','metadata':{'secret':'sensitive-key'}},{'reason':'PRIVATE_EMAIL_VALUE'}]}},response=httpx.Response(503,headers={'Retry-After':'17','secret':'sensitive-key'}))
 safe=safeGeminiErrorMetadata(error)
 assert safe=={'upstreamStatus':503,'providerStatus':'UNAVAILABLE','reasons':['MODEL_OVERLOADED'],'retryAfterSeconds':17}
 assert 'sensitive-key' not in json.dumps(safe) and 'prompt' not in json.dumps(safe)

@pytest.mark.parametrize('status,field,retry',[([],{},'sensitive-key'),('PRIVATE_CONTENT','private.email.body','99999999'),(None,None,'-1')])
def testMalformedOrUnknownMetadataIsIgnored(status,field,retry):
 from app.providers.geminiProvider import safeGeminiErrorMetadata
 error=errors.ServerError(503,{'error':{'status':status,'details':[{'reason':'UNKNOWN','fieldViolations':[{'field':field,'description':'private'}]}]}},response=httpx.Response(503,headers={'Retry-After':retry}))
 assert safeGeminiErrorMetadata(error)=={'upstreamStatus':503}

def testRejectedCandidateParameterMetadataUsesCanonicalNameOnly():
 from app.providers.geminiProvider import safeGeminiErrorMetadata
 error=errors.ClientError(400,{'error':{'status':'INVALID_ARGUMENT','details':[{'fieldViolations':[{'field':'generation_config.candidate_count','description':'private error body'}]}]}})
 assert safeGeminiErrorMetadata(error)=={'upstreamStatus':400,'providerStatus':'INVALID_ARGUMENT','invalidParameter':'candidateCount'}

def testSafeMetadataLoggingDoesNotAlterErrorMapping(sdk,caplog):
 import logging
 _,client=sdk;client.models.generate_content.side_effect=errors.ServerError(503,{'error':{'status':'UNAVAILABLE','message':'sensitive-key private draft'}})
 with caplog.at_level(logging.DEBUG,logger='app.providers.geminiProvider'):
  with pytest.raises(ProviderUnavailable):provider().chat('synthetic trusted','synthetic input')
 assert 'UNAVAILABLE' in caplog.text and 'sensitive-key' not in caplog.text and 'private draft' not in caplog.text


@pytest.mark.parametrize('selected',['gemini-3.8-flash','gemini-3.5-flash-lite','models/gemini-3.5-flash-lite','gemini-4-carbon'])
def testModernGeminiOmitsCandidateCountOnActualSdkWire(selected):
 captured=[]
 def respond(request):
  captured.append(json.loads(request.content));return httpx.Response(200,json={'candidates':[{'finishReason':'STOP','content':{'role':'model','parts':[{'text':'Synthetic complete response.'}]}}]})
 p=GeminiProvider('synthetic-test-only',selected);client=httpx.Client(transport=httpx.MockTransport(respond));p.clientOptions['http_options'].httpx_client=client
 try:assert p.chat('synthetic trusted','synthetic input')=='Synthetic complete response.'
 finally:client.close()
 assert 'candidateCount' not in captured[0]['generationConfig']

def testLegacyGeminiRetainsSingleCandidateRequest(sdk):
 _,client=sdk;p=GeminiProvider('synthetic-test-only','gemini-2.5-flash');p.chat('synthetic','synthetic')
 assert client.models.generate_content.call_args.kwargs['config'].candidate_count==1

def testMultipleReturnedCandidatesStillFailClosed(sdk):
 _,client=sdk;wire=response();wire.candidates=wire.candidates*2;client.models.generate_content.return_value=wire
 with pytest.raises(ProviderUnavailable):provider().chat('synthetic','synthetic')
