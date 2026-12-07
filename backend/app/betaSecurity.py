"""Opt-in public/private beta boundary. Never stores email bodies or plaintext codes."""
from collections import deque
import asyncio
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import ipaddress
import json
import logging
import os
from pathlib import Path
import re
from threading import BoundedSemaphore, Lock
from time import monotonic
from urllib.parse import urlparse
from .providers.geminiProvider import GeminiProvider
from .providers.geminiBudget import endpointBudget
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from .usageProtection import UsageSettings, UsageLedger, usagePolicyHash
from .hostedInputs import HostedInputPolicy
from .providers.ollamaProvider import OllamaProvider

inferencePaths={'/api/improve','/api/adaptResponse','/api/readerAnalysis','/api/review'}
betaContext=ContextVar('betaContext',default=None)
inferenceEndpoint=ContextVar('inferenceEndpoint',default=None)
logger=logging.getLogger(__name__)


def envFlag(name,default='false'):
    value=os.getenv(name,default).lower()
    if value not in {'true','false'}:raise ValueError(f'{name} must be true or false')
    return value=='true'


@dataclass(frozen=True)
class BetaSettings:
    enabled: bool=False
    origins: tuple[str,...]=('http://localhost:5173','http://127.0.0.1:5173')
    codeFile: str=''
    maxRequestBytes: int=262144
    requestsPerMinute: int=60
    inferencesPerMinute: int=4
    failedAuthPerMinute: int=10
    maxRequests: int=8
    trustCloudflareIp: bool=False
    accessMode: str='private'
    usage: UsageSettings|None=None
    inputMode: str="general"
    inferenceEnabled: bool=True

    @classmethod
    def fromEnvironment(cls):
        usageEnabled=envFlag('USAGE_PROTECTION_ENABLED')
        inferenceEnabled=envFlag('INFERENCE_ENABLED','true')
        if os.getenv('RENDER')=='true' and not usageEnabled:raise ValueError('Render deployment requires durable usage protection.')
        if not envFlag('BETA_ENABLED'):
            if usageEnabled:raise ValueError('Durable hosted usage protection requires BETA_ENABLED=true.')
            return cls()
        origins=tuple(x.strip() for x in os.getenv('BETA_ALLOWED_ORIGINS','https://ritmoagent.netlify.app').split(',') if x.strip())
        if not origins:raise ValueError('Beta requires explicit allowed origins')
        for origin in origins:
            parsed=urlparse(origin)
            if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment or '*' in origin:
                raise ValueError('Beta origins must be exact HTTPS origins without paths or wildcards')
        # Validate the explicitly selected provider without connecting or falling back.
        providerName=os.getenv('COMMUNICATION_PROVIDER')
        if providerName=='ollama':
            OllamaProvider(os.getenv('OLLAMA_BASE_URL','http://127.0.0.1:11434'),os.getenv('OLLAMA_MODEL','qwen3.5:4b'))
        elif providerName=='gemini':
            apiKey=os.getenv('GEMINI_API_KEY')
            if apiKey and (not apiKey.strip() or apiKey!=apiKey.strip()):
                raise ValueError('Beta Gemini requires a nonempty server-side API key without surrounding whitespace')
            if inferenceEnabled:GeminiProvider(apiKey,os.getenv('GEMINI_MODEL'))
            elif not re.fullmatch(r'(?:models/)?gemini-[a-zA-Z0-9._-]+',os.getenv('GEMINI_MODEL','')):
                raise ValueError('Paused Gemini still requires a valid explicit GEMINI_MODEL')
        else:
            raise ValueError('Beta requires an explicitly configured Ollama or Gemini provider')
        accessMode=os.getenv('BETA_ACCESS_MODE','private')
        if accessMode not in {'private','public'}:raise ValueError('BETA_ACCESS_MODE must be private or public')
        codeFile=os.getenv('BETA_CODE_FILE','') if accessMode=='private' else ''
        if accessMode=='private' and not codeFile:raise ValueError('Private beta requires a private access-code file')
        def integer(name,default,maximum):
            value=int(os.getenv(name,str(default)))
            if not 1<=value<=maximum:raise ValueError(f'Invalid {name}')
            return value
        inputMode=os.getenv('HOSTED_INPUT_MODE','general')
        if inputMode not in {'general','synthetic'}:raise ValueError('HOSTED_INPUT_MODE must be general or synthetic')
        usage=UsageSettings.fromEnvironment(confirmFunding=inferenceEnabled) if usageEnabled else None
        if usage and usage.endpointReservations and (providerName!='gemini' or os.getenv('GEMINI_MODEL') not in {'gemini-3.5-flash-lite','models/gemini-3.5-flash-lite'}):
            raise ValueError('Endpoint cost policy requires the reviewed Gemini model.')
        if usage is not None and inferenceEnabled:
            if providerName=='gemini' and usage.requestCostCeilingMicros and not envFlag('GEMINI_PAID_SERVICE_CONFIRMED'):
                raise ValueError('Paid Gemini service configuration must be confirmed before funded inference.')
            if not envFlag('HOSTED_PROVIDER_ELIGIBILITY_CONFIRMED'):raise ValueError('Hosted provider/audience eligibility must be reviewed before activation.')

        settings=cls(True,origins,codeFile,integer('BETA_MAX_REQUEST_BYTES',262144,2097152),
            integer('BETA_REQUESTS_PER_MINUTE',60,1000),integer('BETA_INFERENCES_PER_MINUTE',4,60),
            integer('BETA_FAILED_AUTH_PER_MINUTE',10,100),integer('BETA_MAX_REQUESTS',8,32),envFlag('BETA_TRUST_CLOUDFLARE_IP'),accessMode,usage,inputMode,inferenceEnabled)
        if accessMode=='private':readCodes(codeFile)  # Fail startup closed; never silently fall back to local-open mode.
        return settings


def readCodes(filename):
    try:
        with Path(filename).open('rb') as handle:content=handle.read(65537)
        if len(content)>65536:raise ValueError('Too large')
        data=json.loads(content)
        if set(data)!={'version','codes'} or type(data.get('version')) is not int or data['version']!=1 or not isinstance(data.get('codes'),list) or len(data['codes'])>128:raise ValueError('Invalid store')
        seen=set()
        for code in data['codes']:
            if set(code)!={'codeId','tokenHash','enabled','expiresAt'} or not re.fullmatch(r'[A-Za-z0-9_-]{3,48}',code['codeId']) or code['codeId'] in seen:raise ValueError('Invalid identity')
            if not re.fullmatch(r'[a-f0-9]{64}',code['tokenHash']) or type(code['enabled']) is not bool:raise ValueError('Invalid verifier')
            expiry=datetime.fromisoformat(code['expiresAt'])
            if expiry.tzinfo is None:raise ValueError('Expiry requires timezone')
            seen.add(code['codeId'])
        return data
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as error:
        raise ValueError('Beta access configuration unavailable') from error


class WindowLimits:
    def __init__(self):self.windows={};self.lock=Lock()
    def admit(self,key,limit):
        now=monotonic()
        with self.lock:
            for stale in [k for k,v in self.windows.items() if not v or v[-1]<=now-60]:del self.windows[stale]
            if key not in self.windows and len(self.windows)>=4096:return False
            times=self.windows.setdefault(key,deque())
            while times and times[0]<=now-60:times.popleft()
            if len(times)>=limit:return False
            times.append(now);return True


class BetaControl:
    def __init__(self,settings):
        self.settings=settings
        self.requests=BoundedSemaphore(settings.maxRequests)
        self.inference=BoundedSemaphore(1)
        self.limits=WindowLimits()
        self.failedAuthLimits=WindowLimits()
        self.hostedPolicy=HostedInputPolicy() if settings.usage and settings.inputMode=="synthetic" else None
        self.usageLedger=UsageLedger(settings.usage,usagePolicyHash(settings.inputMode)) if settings.usage else None
        if self.usageLedger:self.usageLedger.verify()

    def beforeInference(self,requestData,costMicros=None):
        if not self.settings.inferenceEnabled:
            raise HTTPException(503,'Live AI functionality is not yet activated.')
        if self.usageLedger is not None:
            if self.hostedPolicy:self.hostedPolicy.checkCloud(requestData)
            self.usageLedger.reserve(costMicros)

    def authenticate(self,authorization):
        if not authorization or len(authorization)>200 or authorization[:7].lower()!='bearer ':return None
        token=authorization[7:]
        if not re.fullmatch(r'[A-Za-z0-9_-]{3,48}\.[A-Za-z0-9_-]{43}',token):return None
        identity=token.split('.',1)[0]
        data=readCodes(self.settings.codeFile)
        matched=next((entry for entry in data['codes'] if entry['codeId']==identity),None)
        candidate=hashlib.sha256(token.encode()).hexdigest()
        valid=hmac.compare_digest(candidate,matched['tokenHash'] if matched else '0'*64)
        if not valid or not matched or not matched['enabled'] or datetime.fromisoformat(matched['expiresAt'])<=datetime.now(timezone.utc):return None
        return identity


class GuardedGeminiProvider(GeminiProvider):
    def __init__(self,apiKey,model,control):
        super().__init__(apiKey,model);self.control=control
    def chat(self,*args,**kwargs):
        if not self.control.inference.acquire(blocking=False):
            raise HTTPException(503,'Beta inference capacity is busy; try again later.',headers={'Retry-After':'15'})
        # The worker owns the slot through the cloud request and response checks.
        try:
            usage=self.control.settings.usage
            self.budgetPolicy=endpointBudget(inferenceEndpoint.get()) if isinstance(usage,UsageSettings) and usage.endpointReservations else None
            self.control.beforeInference(args[1] if len(args)>1 else kwargs.get('requestData'),self.budgetPolicy.reservationMicros if self.budgetPolicy else None)
            return super().chat(*args,**kwargs)
        finally:
            self.budgetPolicy=None
            self.control.inference.release()


class GuardedOllamaProvider(OllamaProvider):
    def __init__(self,baseUrl,model,control):
        super().__init__(baseUrl,model);self.control=control
    def chat(self,*args,**kwargs):
        if not self.control.inference.acquire(blocking=False):
            raise HTTPException(503,'Beta inference capacity is busy; try again later.',headers={'Retry-After':'15'})
        # This guard is owned by the WORKER, not the HTTP task. Cancellation of
        # a waiting browser cannot release capacity before local inference ends.
        try:
            self.control.beforeInference(args[1] if len(args)>1 else kwargs.get('requestData'))
            return super().chat(*args,**kwargs)
        finally:self.control.inference.release()


def header(scope,name):
    values=[value for key,value in scope.get('headers',[]) if key.lower()==name]
    return values[0].decode('latin-1') if len(values)==1 else None


async def reject(send,status,detail,retry=False):
    headers=[(b'content-type',b'application/json'),(b'cache-control',b'no-store'),(b'x-content-type-options',b'nosniff')]
    if status==401:headers.append((b'www-authenticate',b'Bearer'))
    if retry:headers.append((b'retry-after',b'60'))
    await send({'type':'http.response.start','status':status,'headers':headers})
    await send({'type':'http.response.body','body':json.dumps({'detail':detail}).encode()})


class BetaBoundary:
    def __init__(self,app,control):self.app=app;self.control=control
    async def __call__(self,scope,receive,send):
        if scope['type']!='http':return await self.app(scope,receive,send)
        settings=self.control.settings
        if not settings.enabled:return await self.app(scope,receive,send)
        path=scope['path']
        if not path.startswith('/api/'):return await reject(send,404,'Not found.')
        if scope['method'] not in {'GET','POST'}:return await reject(send,405,'Method not allowed.')
        if len([key for key,_ in scope.get('headers',[]) if key.lower()==b'origin'])>1:return await reject(send,403,'Origin not allowed.')
        origin=header(scope,b'origin')
        if origin is not None and origin not in settings.origins:return await reject(send,403,'Origin not allowed.')
        peer=(scope.get('client') or ('unknown',0))[0]
        # Only enable behind a loopback-only tunnel and --no-proxy-headers.
        if settings.trustCloudflareIp and peer in {'127.0.0.1','::1'}:
            candidate=header(scope,b'cf-connecting-ip')
            try:peer=str(ipaddress.ip_address(candidate))
            except (ValueError,TypeError):pass
        # Public beta has no bearer gate; identity is used only for bounded rate buckets.
        try:identity='public:'+peer if settings.accessMode=='public' else self.control.authenticate(header(scope,b'authorization'))
        except ValueError:return await reject(send,503,'Beta access configuration unavailable.')
        if identity is None and settings.usage is not None and path=='/api/health' and scope['method']=='GET' and not header(scope,b'authorization'):
            # Render liveness probe: no provider/configuration/authentication claim.
            return await JSONResponse({'status':'ok'},headers={'Cache-Control':'no-store'})(scope,receive,send)
        if identity is None:
            allowed=self.control.failedAuthLimits.admit(('failedAuth',peer),settings.failedAuthPerMinute)
            return await reject(send,401 if allowed else 429,'A valid beta access code is required.' if allowed else 'Too many attempts; try later.',not allowed)
        # Deny before body processing, quota reservation or provider construction.
        # Health and deterministic validation remain available while pre-launch.
        if scope['method']=='POST' and path in inferencePaths and not settings.inferenceEnabled:
            return await reject(send,503,'Live AI functionality is not yet activated.')
        if not self.control.limits.admit(('requests',identity),settings.requestsPerMinute):return await reject(send,429,'Beta request limit reached; try later.',True)
        if path in inferencePaths and not self.control.limits.admit(('inferences',identity),settings.inferencesPerMinute):return await reject(send,429,'Beta inference limit reached; try later.',True)
        # Keep a global hosted/anonymous minute budget as well as per-user buckets.
        if (settings.accessMode=='public' or settings.usage is not None) and path in inferencePaths and not self.control.limits.admit(('globalInferences','global'),settings.inferencesPerMinute):return await reject(send,429,'Beta inference limit reached; try later.',True)
        if not self.control.requests.acquire(blocking=False):return await reject(send,503,'Beta request capacity is busy; try later.',True)
        context=betaContext.set(self.control)
        endpointContext=inferenceEndpoint.set(path)
        started=False
        try:
            lengths=[value for key,value in scope.get('headers',[]) if key.lower()==b'content-length']
            if lengths:
                if len(lengths)!=1 or not lengths[0].isdigit():return await reject(send,400,'Invalid request length.')
                if int(lengths[0])>settings.maxRequestBytes:return await reject(send,413,'Request exceeds the beta size limit.')
            content=bytearray()
            try:
                async with asyncio.timeout(10):
                    while True:
                        message=await receive()
                        if message['type']=='http.disconnect':return
                        chunk=message.get('body',b'')
                        if len(content)+len(chunk)>settings.maxRequestBytes:return await reject(send,413,'Request exceeds the beta size limit.')
                        content.extend(chunk)
                        if not message.get('more_body',False):break
            except TimeoutError:return await reject(send,408,'Request upload timed out.')
            if self.control.hostedPolicy is not None and scope['method']=='POST':
                if path=='/api/review':return await reject(send,403,'Additional model review is disabled for hosted evaluation.')
                if path in inferencePaths|{'/api/analyze','/api/validate','/api/adaptResponse/validate'}:
                    try:self.control.hostedPolicy.check(json.loads(content))
                    except (ValueError,TypeError):return await reject(send,422,'Use the approved synthetic source inputs.')
                    except HTTPException as error:return await reject(send,error.status_code,error.detail)
            used=False
            async def replay():
                nonlocal used
                if not used:
                    used=True;return {'type':'http.request','body':bytes(content),'more_body':False}
                return await receive()
            async def safeSend(message):
                nonlocal started
                if message['type']=='http.response.start':
                    started=True
                    headers=[(k,v) for k,v in message.get('headers',[]) if k.lower()!=b'cache-control']
                    headers.extend([(b'cache-control',b'no-store'),(b'x-content-type-options',b'nosniff')])
                    message={**message,'headers':headers}
                await send(message)
            await self.app(scope,replay,safeSend)
        except Exception as error:
            # No exception repr, request bodies, auth values or model output in responses/logs.
            if not started:await reject(send,500,'Beta request could not be completed.')
            logger.warning('betaRequestFailed type=%s',type(error).__name__)
        finally:
            inferenceEndpoint.reset(endpointContext)
            betaContext.reset(context);self.control.requests.release()
