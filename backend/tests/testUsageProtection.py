"""Offline transaction simulator: executes counter SQL on SQLite, not production PostgreSQL.
No fallback exists in application code. External Neon/Postgres verification is separate.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime,timedelta,timezone,date
import json,sqlite3
from unittest.mock import MagicMock
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.usageProtection import UsageLedger,UsageSettings,schemaSql,usagePolicyHash
from app.hostedInputs import HostedInputPolicy
from app.betaSecurity import BetaSettings,BetaControl,GuardedGeminiProvider
from app.main import createApp
from app.betaCodes import updateCodes
from app.providers.geminiProvider import GeminiProvider
from app.providers.modelProvider import ProviderUnavailable

productionConnect=UsageLedger.connect

class OfflineTransaction:
    def __init__(self,store):self.store=store
    def __enter__(self):
        self.connection=sqlite3.connect(self.store.path,timeout=10)
        self.connection.row_factory=sqlite3.Row
        self.connection.execute('BEGIN IMMEDIATE')
        return self
    def __exit__(self,kind,value,trace):
        try:
            if kind:self.connection.rollback()
            else:self.connection.commit()
        finally:self.connection.close()
    def execute(self,sql,values=()):
        if 'clock_timestamp() AS' in sql:
            return OneRow({'utcNow':self.store.now})
        if 'INSERT INTO' in sql:
            sql=sql.replace("(clock_timestamp() AT TIME ZONE 'UTC')::date",'%s')
            values=(*values[:2],self.store.now.date().isoformat(),*values[2:])
        sql=sql.replace(' FOR UPDATE','').replace('%s','?')
        values=tuple(value.isoformat() if isinstance(value,date) else value for value in values)
        cursor=self.connection.execute(sql,values)
        return OneRow(cursor.fetchone() if cursor.description else None)

class OneRow:
    def __init__(self,row):self.row=row
    def fetchone(self):
        if self.row is None:return None
        result=dict(self.row)
        if isinstance(result.get('dayDate'),str):result['dayDate']=date.fromisoformat(result['dayDate'])
        if 'enabled' in result:result['enabled']=bool(result['enabled'])
        return result

class OfflineStore:
    def __init__(self,path):self.path=path;self.now=datetime(2026,12,3,12,tzinfo=timezone.utc)
    def connect(self):return OfflineTransaction(self)

@pytest.fixture
def ledger(tmp_path,monkeypatch):
    policy=HostedInputPolicy();store=OfflineStore(tmp_path/'usage.sqlite')
    settings=UsageSettings('postgresql://synthetic:synthetic@database.invalid/usage','test-scope')
    monkeypatch.setattr(UsageLedger,'connect',lambda self:store.connect())
    value=UsageLedger(settings,policy.contentHash);value.administer('init')
    return value,store,policy


def testDailyAndTotalCapsSurviveNewClientsAndDayRollover(ledger):
    value,store,_=ledger
    for _ in range(50):value.reserve()
    with pytest.raises(HTTPException) as e:value.reserve()
    assert e.value.status_code==429
    restarted=UsageLedger(value.settings,value.policyHash);restarted.verify()
    assert restarted.administer('status')['totalUsed']==50
    for day in range(1,4):
        store.now+=timedelta(days=1)
        for _ in range(50):restarted.reserve()
    store.now+=timedelta(days=1)
    with pytest.raises(HTTPException):restarted.reserve()
    assert restarted.administer('status')['totalUsed']==200


def testConcurrentReservationsCannotOverrunAllocation(ledger):
    value,_,_=ledger
    value=UsageLedger(replace(value.settings,dailyLimit=7,totalLimit=7),value.policyHash)
    def attempt(_):
        try:UsageLedger(value.settings,value.policyHash).reserve();return True
        except HTTPException:return False
    with ThreadPoolExecutor(max_workers=12) as pool:accepted=list(pool.map(attempt,range(60)))
    assert sum(accepted)==7 and value.administer('status')['totalUsed']==7


def testDatabaseCapsCannotBeRaisedByOnlyChangingEnvironment(ledger):
    value,_,_=ledger
    raised=UsageLedger(replace(value.settings,dailyLimit=500,totalLimit=2000),value.policyHash)
    for _ in range(50):raised.reserve()
    with pytest.raises(HTTPException):raised.reserve()
    raised.administer('configure');raised.reserve()
    assert raised.administer('status')['totalUsed']==51


def testPauseResumeAndInitNeverResetCounters(ledger):
    value,_,_=ledger;value.reserve();value.administer('pause')
    with pytest.raises(HTTPException):value.reserve()
    with pytest.raises(Exception):value.administer('init')
    assert value.administer('status')['totalUsed']==1
    value.administer('resume');value.reserve()
    assert value.administer('status')['totalUsed']==2


def testMonetaryCeilingReservedConservativelyAndNotRefunded(ledger):
    value,store,_=ledger
    funded=UsageLedger(replace(value.settings,requestCostCeilingMicros=5,dailyBudgetMicros=12,totalBudgetMicros=15),value.policyHash)
    funded.administer('configure');funded.reserve();funded.reserve()
    with pytest.raises(HTTPException):funded.reserve()
    assert funded.administer('status')['totalReservedMicros']==10
    store.now+=timedelta(days=1);funded.reserve()
    with pytest.raises(HTTPException):funded.reserve()
    assert funded.administer('status')['totalReservedMicros']==15


def testEndpointReservationsPreservePriorUsageAndRespectMixedCosts(ledger):
    value,store,_=ledger
    prior=UsageLedger(replace(value.settings,requestCostCeilingMicros=500000,dailyBudgetMicros=2000000,totalBudgetMicros=9000000),value.policyHash)
    prior.administer('configure');prior.reserve();prior.reserve()
    before=prior.administer('status')
    current=UsageLedger(replace(prior.settings,endpointReservations=True,requestCostCeilingMicros=20000,dailyBudgetMicros=1000000,dailyLimit=100,totalLimit=1000),value.policyHash)
    current.administer('configure')
    after=current.administer('status')
    for key in ('dayDate','dayUsed','totalUsed','dayReservedMicros','totalReservedMicros','enabled'):assert before[key]==after[key]
    with pytest.raises(HTTPException) as e:current.reserve(10000)
    assert e.value.status_code==429
    store.now+=timedelta(days=1)
    for _ in range(33):current.reserve(10000);current.reserve(20000)
    assert current.administer('status')['dayReservedMicros']==990000
    with pytest.raises(HTTPException):current.reserve(20000)
    current.reserve(10000)
    with pytest.raises(HTTPException):current.reserve(10000)
    assert current.administer('status')['totalReservedMicros']==2000000
    for cost in (0,-1,True,10001,30000):
        with pytest.raises(HTTPException):current.reserve(cost)


def testEndpointConcurrentCostsCannotBypassBudget(ledger):
    value,_,_=ledger
    current=UsageLedger(replace(value.settings,endpointReservations=True,requestCostCeilingMicros=20000,dailyBudgetMicros=100000,totalBudgetMicros=100000),value.policyHash)
    current.administer('configure')
    def attempt(cost):
        try:current.reserve(cost);return cost
        except HTTPException:return 0
    with ThreadPoolExecutor(max_workers=10) as pool:accepted=list(pool.map(attempt,[10000,20000]*15))
    assert sum(accepted)==100000
    assert current.administer('status')['totalReservedMicros']==100000


def testEndpointHttpCostsAndExhaustionBlockBeforeAnyGoogleCall(ledger,monkeypatch):
    from google.genai import types
    value,_,_=ledger
    current=UsageLedger(replace(value.settings,endpointReservations=True,requestCostCeilingMicros=20000,dailyBudgetMicros=30000,totalBudgetMicros=30000),usagePolicyHash('general'))
    current.administer('configure')
    settings=BetaSettings(enabled=True,accessMode='public',usage=current.settings)
    for key,val in {'COMMUNICATION_PROVIDER':'gemini','GEMINI_API_KEY':'synthetic-only','GEMINI_MODEL':'gemini-3.5-flash-lite'}.items():monkeypatch.setenv(key,val)
    factory=MagicMock();sdk=factory.return_value.__enter__.return_value
    sdk.models.count_tokens.return_value=types.CountTokensResponse(total_tokens=100)
    def generated(**kwargs):
        assert current.administer('status')['totalReservedMicros'] in {10000,30000}
        output={'primaryStyle':None,'uncertainty':'insufficientEvidence','observations':[]} if 'receivedEmail' in json.loads(kwargs['contents'].parts[0].text) and kwargs['config'].max_output_tokens==2048 else {'adaptedDraft':'Three panels remain.','styleAdjustments':[]}
        return types.GenerateContentResponse(candidates=[types.Candidate(finish_reason='STOP',content=types.Content(role='model',parts=[types.Part(text=json.dumps(output))]))])
    sdk.models.generate_content.side_effect=generated
    monkeypatch.setattr('app.providers.geminiProvider.genai.Client',factory)
    with TestClient(createApp(settings)) as api:
        assert api.post('/api/readerAnalysis',json={'receivedEmail':'Please check the three panels.'}).status_code==200
        assert current.administer('status')['totalReservedMicros']==10000
        assert api.post('/api/adaptResponse',json={'originalDraft':'Three panels remain.','targetStyle':'Analytical','audience':{'group':'Reader'}}).status_code==200
        assert current.administer('status')['totalReservedMicros']==30000
        counts=(sdk.models.count_tokens.call_count,sdk.models.generate_content.call_count)
        assert api.post('/api/readerAnalysis',json={'receivedEmail':'Please check the three panels.'}).status_code==429
        assert counts==(sdk.models.count_tokens.call_count,sdk.models.generate_content.call_count)==(2,2)
    assert current.administer('status')['totalUsed']==2


def testEndpointConfigurationRejectsUnreviewedModelsAndInvalidCosts(monkeypatch):
    config={'BETA_ENABLED':'true','BETA_ACCESS_MODE':'public','COMMUNICATION_PROVIDER':'gemini',
        'GEMINI_API_KEY':'synthetic-only','GEMINI_MODEL':'gemini-3.5-flash-lite','INFERENCE_ENABLED':'true',
        'USAGE_PROTECTION_ENABLED':'true','USAGE_DATABASE_URL':'postgresql://synthetic@database.invalid/usage',
        'USAGE_ENDPOINT_RESERVATIONS_ENABLED':'true','USAGE_REQUEST_COST_CEILING_MICROS':'20000',
        'USAGE_DAILY_BUDGET_MICROS':'1000000','USAGE_TOTAL_BUDGET_MICROS':'9000000',
        'GEMINI_PAID_SERVICE_CONFIRMED':'true','HOSTED_PROVIDER_ELIGIBILITY_CONFIRMED':'true','USAGE_COST_BOUND_CONFIRMED':'true'}
    for key,val in config.items():monkeypatch.setenv(key,val)
    assert BetaSettings.fromEnvironment().usage.endpointReservations
    monkeypatch.setenv('GEMINI_MODEL','gemini-3.8-flash')
    with pytest.raises(ValueError,match='reviewed Gemini model'):BetaSettings.fromEnvironment()
    monkeypatch.setenv('GEMINI_MODEL','gemini-3.5-flash-lite');monkeypatch.setenv('USAGE_REQUEST_COST_CEILING_MICROS','10000')
    with pytest.raises(ValueError,match='reviewed 20000'):BetaSettings.fromEnvironment()
    monkeypatch.setenv('USAGE_ENDPOINT_RESERVATIONS_ENABLED','sometimes')
    with pytest.raises(ValueError):UsageSettings.fromEnvironment()


def testUnknownEndpointCannotUseCheaperReservation(ledger,monkeypatch):
    value,_,_=ledger
    current=UsageLedger(replace(value.settings,endpointReservations=True,requestCostCeilingMicros=20000,dailyBudgetMicros=30000,totalBudgetMicros=30000),value.policyHash)
    current.administer('configure')
    control=BetaControl(BetaSettings(usage=current.settings,inputMode='synthetic'))
    called=MagicMock();monkeypatch.setattr(GeminiProvider,'chat',called)
    with pytest.raises(HTTPException):GuardedGeminiProvider('synthetic-only','gemini-3.5-flash-lite',control).chat('trusted','synthetic')
    called.assert_not_called();assert current.administer('status')['totalUsed']==0


def testMissingDatabaseAndChangedPolicyFailClosed(ledger,monkeypatch):
    value,_,_=ledger
    changed=UsageLedger(value.settings,'different-policy')
    with pytest.raises(ValueError):changed.verify()
    with pytest.raises(HTTPException):changed.reserve()
    def unavailable(self):raise RuntimeError('private database credential')
    monkeypatch.setattr(UsageLedger,'connect',unavailable)
    with pytest.raises(HTTPException) as error:value.reserve()
    assert error.value.status_code==503 and 'credential' not in str(error.value)
    with pytest.raises(ValueError) as error:value.verify()
    assert 'credential' not in str(error.value)


def testBackwardsDatabaseDateFailsClosed(ledger):
    value,store,_=ledger;value.reserve();store.now-=timedelta(days=1)
    with pytest.raises(HTTPException) as error:value.reserve()
    assert error.value.status_code==503 and value.administer('status')['totalUsed']==1


def testCommitFailurePreventsProviderCallAndDoesNotReleaseQuotaEarly(ledger,monkeypatch):
    value,_,policy=ledger
    control=BetaControl(BetaSettings());control.hostedPolicy=policy;control.usageLedger=value
    called=MagicMock();monkeypatch.setattr(GeminiProvider,'chat',called)
    realConnect=value.connect
    class CommitFailure:
        def __enter__(self):self.transaction=realConnect();return self.transaction.__enter__()
        def __exit__(self,*args):self.transaction.__exit__(*args);raise RuntimeError('unknown commit result')
    monkeypatch.setattr(value,'connect',lambda:CommitFailure())
    provider=GuardedGeminiProvider('synthetic-only','gemini-3.5-flash-lite',control)
    with pytest.raises(HTTPException):provider.chat('trusted',json.dumps({'receivedEmail':next(iter(policy.readerEmails))}))
    called.assert_not_called()
    assert control.inference.acquire(blocking=False);control.inference.release()


def testProviderFailureConsumesItsReservedAttempt(ledger,monkeypatch):
    value,_,policy=ledger
    control=BetaControl(BetaSettings());control.hostedPolicy=policy;control.usageLedger=value
    def failure(*args,**kw):raise ProviderUnavailable('Synthetic failure')
    monkeypatch.setattr(GeminiProvider,'chat',failure)
    with pytest.raises(ProviderUnavailable):GuardedGeminiProvider('synthetic-only','gemini-3.5-flash-lite',control).chat('trusted',json.dumps({'receivedEmail':next(iter(policy.readerEmails))}))
    assert value.administer('status')['totalUsed']==1


def testHostedGateBlocksCustomContentAndOptionalCloudReview(ledger,monkeypatch,tmp_path):
    value,_,policy=ledger
    path=tmp_path/'codes.json';code=updateCodes(path,'create','reviewer01')
    settings=BetaSettings(enabled=True,origins=('https://ritmoagent.netlify.app',),codeFile=str(path),usage=value.settings,inputMode="synthetic")
    forbidden=MagicMock(side_effect=AssertionError('No provider call allowed'))
    monkeypatch.setattr(GeminiProvider,'chat',forbidden)
    with TestClient(createApp(settings)) as client:
        assert client.get('/api/health').json()=={'status':'ok'}
        assert client.post('/api/readerAnalysis',json={'receivedEmail':'private content'}).status_code==401
        headers={'Authorization':'Bearer '+code}
        assert client.post('/api/readerAnalysis',headers=headers,json={'receivedEmail':'private content'}).status_code==422
        assert client.post('/api/review',headers=headers,json={}).status_code==403
        assert client.get('/api/health',headers=headers).json()['betaAccessVerified'] is True
    assert value.administer('status')['totalUsed']==0
    forbidden.assert_not_called()


def testSyntheticBoundaryChecksAllCloudFields(ledger):
    _,_,policy=ledger
    source,incoming=next(iter(policy.responses.items()))
    good={'originalDraft':source,'receivedEmail':incoming,'targetStyle':'Driver','audience':{'group':'Reader'},'clarifications':[]}
    policy.checkCloud(json.dumps(good))
    for changed in [dict(good,receivedEmail='private email'),dict(good,originalDraft='custom draft'),dict(good,audience={'group':'Reader','preferences':'private details'}),dict(good,clarifications=[{'answer':'private'}]),dict(good,improvedDraft='private output')]:
        with pytest.raises(HTTPException):policy.checkCloud(json.dumps(changed))
    with pytest.raises(HTTPException):policy.check({'receivedEmail':{}})


def testUsageConfigurationRequiresFundingAndEligibilityReview(monkeypatch):
    monkeypatch.setenv('USAGE_DATABASE_URL','postgresql://synthetic:synthetic@database.invalid/usage')
    monkeypatch.delenv('USAGE_FREE_ONLY_CONFIRMED',raising=False)
    with pytest.raises(ValueError):UsageSettings.fromEnvironment()
    monkeypatch.setenv('USAGE_FREE_ONLY_CONFIRMED','true')
    assert UsageSettings.fromEnvironment().dailyLimit==50
    monkeypatch.setenv('RENDER','true');monkeypatch.delenv('USAGE_PROTECTION_ENABLED',raising=False)
    with pytest.raises(ValueError,match='durable usage'):BetaSettings.fromEnvironment()


def testNoAutomaticExpirationOrCounterCreationInRuntime():
    assert 'expires' not in schemaSql.lower()




def testMissingInitializedRowIsNotRecreatedAutomatically(ledger):
    value,store,_=ledger
    with sqlite3.connect(store.path) as db:db.execute('DELETE FROM "ritmoUsageLedger"')
    with pytest.raises(ValueError):value.verify()
    with pytest.raises(HTTPException):value.reserve()
    with sqlite3.connect(store.path) as db:assert db.execute('SELECT count(*) FROM "ritmoUsageLedger"').fetchone()[0]==0



def testReservationIsCommittedBeforeTransportAndSharedAcrossProviders(ledger,monkeypatch):
    from app.betaSecurity import GuardedOllamaProvider
    from app.providers.ollamaProvider import OllamaProvider
    value,_,policy=ledger
    control=BetaControl(BetaSettings());control.hostedPolicy=policy;control.usageLedger=value
    body=json.dumps({'receivedEmail':next(iter(policy.readerEmails))})
    def transport(*args,**kwargs):
        assert value.administer('status')['totalUsed']>=1
        return 'synthetic'
    monkeypatch.setattr(GeminiProvider,'chat',transport);monkeypatch.setattr(OllamaProvider,'chat',transport)
    assert GuardedGeminiProvider('synthetic-only','gemini-3.5-flash-lite',control).chat('trusted',body)=='synthetic'
    assert GuardedOllamaProvider('http://127.0.0.1:11434','qwen3.5:4b',control).chat('trusted',body)=='synthetic'
    assert value.administer('status')['totalUsed']==2


def testHostedConfigurationAllowsPublicGeminiAfterEligibilityReview(ledger,monkeypatch,tmp_path):
    value,_,_=ledger;path=tmp_path/'codes.json';updateCodes(path,'create','reviewer01')
    settings={'BETA_ENABLED':'true','COMMUNICATION_PROVIDER':'gemini','GEMINI_API_KEY':'synthetic-only','GEMINI_MODEL':'gemini-3.5-flash-lite','BETA_ACCESS_MODE':'private','BETA_CODE_FILE':str(path),'USAGE_PROTECTION_ENABLED':'true','USAGE_DATABASE_URL':value.settings.databaseUrl,'USAGE_FREE_ONLY_CONFIRMED':'true'}
    for key,val in settings.items():monkeypatch.setenv(key,val)
    monkeypatch.delenv('HOSTED_PROVIDER_ELIGIBILITY_CONFIRMED',raising=False)
    with pytest.raises(ValueError,match='eligibility'):BetaSettings.fromEnvironment()
    monkeypatch.setenv('HOSTED_PROVIDER_ELIGIBILITY_CONFIRMED','true')
    assert BetaSettings.fromEnvironment().usage.dailyLimit==50
    monkeypatch.setenv('BETA_ACCESS_MODE','public')
    assert BetaSettings.fromEnvironment().accessMode=='public'


def testFundedConfigurationNeedsVerifiedExternalCostBound(monkeypatch):
    for key,val in {'USAGE_DATABASE_URL':'postgresql://synthetic:synthetic@database.invalid/usage','USAGE_DAILY_BUDGET_MICROS':'100','USAGE_TOTAL_BUDGET_MICROS':'1000','USAGE_REQUEST_COST_CEILING_MICROS':'10'}.items():monkeypatch.setenv(key,val)
    monkeypatch.delenv('USAGE_COST_BOUND_CONFIRMED',raising=False)
    with pytest.raises(ValueError,match='cost ceiling'):UsageSettings.fromEnvironment()
    monkeypatch.setenv('USAGE_COST_BOUND_CONFIRMED','true')
    assert UsageSettings.fromEnvironment().requestCostCeilingMicros==10



def testHostedAllowedWorkflowCountsOnlyInferenceAndKeepsReviewRequired(ledger,monkeypatch,tmp_path):
    value,_,policy=ledger;path=tmp_path/'codes.json';code=updateCodes(path,'create','reviewer01')
    settings=BetaSettings(enabled=True,codeFile=str(path),usage=value.settings,inputMode="synthetic")
    source,incoming=next(iter(policy.responses.items()))
    audience={'group':'Reader','technicalBackground':'','preferences':'','communicationObjectives':'','requiredDetails':''}
    def output(self,instructions,data,*args,**kwargs):
        assert value.administer('status')['totalUsed']>=1
        parsed=json.loads(data)
        return json.dumps({'adaptedDraft':parsed['originalDraft'],'styleAdjustments':[]} if 'originalDraft' in parsed else {'primaryStyle':None,'uncertainty':'insufficientEvidence','observations':[]})
    monkeypatch.setenv('COMMUNICATION_PROVIDER','gemini');monkeypatch.setenv('GEMINI_API_KEY','synthetic-only');monkeypatch.setenv('GEMINI_MODEL','gemini-3.5-flash-lite')
    monkeypatch.setattr(GeminiProvider,'chat',output)
    with TestClient(createApp(settings)) as client:
        headers={'Authorization':'Bearer '+code}
        assert client.post('/api/readerAnalysis',headers=headers,json={'receivedEmail':incoming}).status_code==200
        request={'originalDraft':source,'receivedEmail':incoming,'targetStyle':'Analytical','audience':audience}
        adapted=client.post('/api/adaptResponse',headers=headers,json=request)
        assert adapted.status_code==200 and adapted.json()['validation']['status']=='reviewRequired'
        validated=client.post('/api/adaptResponse/validate',headers=headers,json={'originalDraft':source,'receivedEmail':incoming,'improvedDraft':source+'\n','audience':audience})
        assert validated.status_code==200 and validated.json()['status']=='reviewRequired'
    assert value.administer('status')['totalUsed']==2


def testReservationMustBeConfirmedByUpdateReturning(ledger,monkeypatch):
    value,_,_=ledger;real=OfflineTransaction.execute
    def noConfirmation(self,sql,values=()):
        result=real(self,sql,values)
        return OneRow(None) if 'RETURNING "totalUsed"' in sql else result
    monkeypatch.setattr(OfflineTransaction,'execute',noConfirmation)
    with pytest.raises(HTTPException) as error:value.reserve()
    assert error.value.status_code==503 and value.administer('status')['totalUsed']==0


def testDatabaseClientUsesVerifiedTlsAndBoundedTimeouts(ledger,monkeypatch):
    import psycopg
    value,_,_=ledger
    # Invoke the captured production method, not the fixture's simulator.
    mocked=MagicMock();monkeypatch.setattr(psycopg,'connect',mocked)
    productionConnect(value)
    assert mocked.call_args.kwargs['sslmode']=='verify-full'
    assert mocked.call_args.kwargs['sslrootcert']=='system'
    assert mocked.call_args.kwargs['connect_timeout']==5



def testPaidGeminiRequiresExplicitPaidServiceReview(ledger,monkeypatch,tmp_path):
    value,_,_=ledger;path=tmp_path/'codes.json';updateCodes(path,'create','reviewer01')
    values={'BETA_ENABLED':'true','BETA_ACCESS_MODE':'private','BETA_CODE_FILE':str(path),'COMMUNICATION_PROVIDER':'gemini','GEMINI_API_KEY':'synthetic-only','GEMINI_MODEL':'gemini-3.5-flash-lite','USAGE_PROTECTION_ENABLED':'true','USAGE_DATABASE_URL':value.settings.databaseUrl,'USAGE_DAILY_BUDGET_MICROS':'100','USAGE_TOTAL_BUDGET_MICROS':'1000','USAGE_REQUEST_COST_CEILING_MICROS':'10','USAGE_COST_BOUND_CONFIRMED':'true','HOSTED_PROVIDER_ELIGIBILITY_CONFIRMED':'true'}
    for key,val in values.items():monkeypatch.setenv(key,val)
    monkeypatch.delenv('GEMINI_PAID_SERVICE_CONFIRMED',raising=False)
    with pytest.raises(ValueError,match='Paid Gemini'):BetaSettings.fromEnvironment()
    monkeypatch.setenv('GEMINI_PAID_SERVICE_CONFIRMED','true')
    assert BetaSettings.fromEnvironment().usage.requestCostCeilingMicros==10



def testInputPolicyFingerprintIsStableAcrossCheckoutLineEndings(monkeypatch):
    from pathlib import Path
    policy=HostedInputPolicy()
    raw=(Path(__file__).parents[1]/'app'/'references'/'hostedSyntheticInputs.json').read_bytes()
    monkeypatch.setattr(Path,'read_bytes',lambda self:raw.replace(b'\n',b'\r\n'))
    assert HostedInputPolicy().contentHash==policy.contentHash



def testHostedMinuteBudgetIsSharedAcrossAccessCodes(ledger,monkeypatch,tmp_path):
    value,_,policy=ledger;path=tmp_path/'codes.json'
    first=updateCodes(path,'create','reviewer01');second=updateCodes(path,'create','reviewer02')
    settings=BetaSettings(enabled=True,codeFile=str(path),usage=value.settings,inferencesPerMinute=1,inputMode="synthetic")
    monkeypatch.setenv('COMMUNICATION_PROVIDER','gemini');monkeypatch.setenv('GEMINI_API_KEY','synthetic-only');monkeypatch.setenv('GEMINI_MODEL','gemini-3.5-flash-lite')
    mocked=MagicMock(return_value=json.dumps({'primaryStyle':None,'uncertainty':'insufficientEvidence','observations':[]}));monkeypatch.setattr(GeminiProvider,'chat',mocked)
    with TestClient(createApp(settings)) as client:
        body={'receivedEmail':next(iter(policy.readerEmails))}
        assert client.post('/api/readerAnalysis',headers={'Authorization':'Bearer '+first},json=body).status_code==200
        assert client.post('/api/readerAnalysis',headers={'Authorization':'Bearer '+second},json=body).status_code==429
    assert mocked.call_count==1 and value.administer('status')['totalUsed']==1


def testGeneralAccountingDoesNotDependOnSyntheticFixtures(monkeypatch):
    original=usagePolicyHash('general')
    monkeypatch.setattr(HostedInputPolicy,'__init__',lambda self: (_ for _ in ()).throw(AssertionError('Not a public dependency')))
    assert usagePolicyHash('general')==original
    with pytest.raises(ValueError):usagePolicyHash('unknown')


def testPublicGeneralWorkflowAllowsNonFixtureContentAndPreservesQuota(ledger,monkeypatch):
    value,_,_=ledger
    general=UsageLedger(value.settings,usagePolicyHash('general'))
    value.reserve()
    general.administer('configure')
    assert general.administer('status')['totalUsed']==1
    monkeypatch.setenv('COMMUNICATION_PROVIDER','gemini')
    monkeypatch.setenv('GEMINI_API_KEY','synthetic-only')
    monkeypatch.setenv('GEMINI_MODEL','gemini-3.5-flash-lite')
    output=MagicMock(return_value=json.dumps({'primaryStyle':None,'uncertainty':'insufficientEvidence','observations':[]}))
    monkeypatch.setattr(GeminiProvider,'chat',output)
    settings=BetaSettings(enabled=True,accessMode='public',usage=value.settings)
    with TestClient(createApp(settings)) as client:
        assert client.get('/api/health').json()['betaAccessMode']=='public'
        body={'receivedEmail':'Synthetic unfamiliar university planning message.'}
        assert client.post('/api/readerAnalysis',json=body).status_code==200
        assert general.administer('status')['totalUsed']==2
        general.administer('pause')
        assert client.post('/api/readerAnalysis',json=body).status_code==503
        assert output.call_count==1
        general.administer('resume')
        assert client.post('/api/readerAnalysis',json=body).status_code==200
        assert general.administer('status')['totalUsed']==3
    assert output.call_count==2


def testGeneralModeUsesExistingAllocationWithoutAutomaticMigration(ledger):
    value,_,_=ledger
    with pytest.raises(ValueError):UsageLedger(value.settings,usagePolicyHash('general')).verify()
    value.reserve()
    migrated=UsageLedger(value.settings,usagePolicyHash('general'))
    migrated.administer('configure');migrated.verify()
    assert migrated.administer('status')['totalUsed']==1


def testPooledTimeoutSettingsAreTransactionLocal(ledger,monkeypatch):
    import psycopg
    value,_,_=ledger
    mocked=MagicMock();monkeypatch.setattr(psycopg,'connect',mocked)
    productionConnect(value)
    assert 'options' not in mocked.call_args.kwargs
    assert mocked.return_value.execute.call_args_list[0].args==("SET LOCAL statement_timeout = '5s'",)
    assert mocked.return_value.execute.call_args_list[1].args==("SET LOCAL lock_timeout = '5s'",)


def testTimeoutSetupFailureClosesConnection(ledger,monkeypatch):
    import psycopg
    value,_,_=ledger
    mocked=MagicMock();mocked.return_value.execute.side_effect=RuntimeError('synthetic failure')
    monkeypatch.setattr(psycopg,'connect',mocked)
    with pytest.raises(RuntimeError):productionConnect(value)
    mocked.return_value.close.assert_called_once()


def testOperatorDirectConnectionDoesNotReplaceRuntimePool(monkeypatch):
    monkeypatch.setenv('USAGE_DATABASE_URL','postgresql://synthetic@pool.invalid/usage')
    monkeypatch.setenv('USAGE_DATABASE_DIRECT_URL','postgresql://synthetic@direct.invalid/usage')
    assert 'pool.invalid' in UsageSettings.fromEnvironment(confirmFunding=False).databaseUrl
    assert 'direct.invalid' in UsageSettings.fromEnvironment(confirmFunding=False,administration=True).databaseUrl


def testNeonVerificationRejectsEquivalentProductionAndCrossBranchUrls():
    from scripts.verifyUsagePostgres import validateTestConnections
    validateTestConnections('postgresql://synthetic@test-pooler.neon.tech/db','postgresql://synthetic@test.neon.tech/db','postgresql://synthetic@production-pooler.neon.tech/db')
    with pytest.raises(ValueError):
        validateTestConnections('postgresql://synthetic@production.neon.tech/db','postgresql://synthetic@production.neon.tech/db','postgresql://synthetic@production-pooler.neon.tech/db')
    with pytest.raises(ValueError):
        validateTestConnections('postgresql://synthetic@test-pooler.neon.tech/db','postgresql://synthetic@production.neon.tech/db','postgresql://synthetic@production-pooler.neon.tech/db')


def testPausedHostingNeedsNoGeminiKeyOrFundingAttestation(ledger,monkeypatch):
    value,_,_=ledger
    values={'BETA_ENABLED':'true','BETA_ACCESS_MODE':'public','COMMUNICATION_PROVIDER':'gemini',
        'GEMINI_MODEL':'gemini-3.5-flash-lite','INFERENCE_ENABLED':'false',
        'USAGE_PROTECTION_ENABLED':'true','USAGE_DATABASE_URL':value.settings.databaseUrl}
    for key,val in values.items():monkeypatch.setenv(key,val)
    for key in ('GEMINI_API_KEY','USAGE_FREE_ONLY_CONFIRMED','USAGE_COST_BOUND_CONFIRMED','GEMINI_PAID_SERVICE_CONFIRMED','HOSTED_PROVIDER_ELIGIBILITY_CONFIRMED'):
        monkeypatch.delenv(key,raising=False)
    settings=BetaSettings.fromEnvironment()
    assert not settings.inferenceEnabled and settings.accessMode=='public' and not settings.codeFile
    monkeypatch.setenv('INFERENCE_ENABLED','true')
    with pytest.raises(Exception):BetaSettings.fromEnvironment()
    monkeypatch.setenv('INFERENCE_ENABLED','false');monkeypatch.setenv('GEMINI_MODEL','invalid')
    with pytest.raises(ValueError):BetaSettings.fromEnvironment()


def testPausedHostingRejectsEveryInferenceBeforeProviderAndCounters(ledger,monkeypatch):
    value,_,_=ledger
    settings=BetaSettings(enabled=True,accessMode='public',usage=value.settings,inputMode='synthetic',inferenceEnabled=False)
    monkeypatch.setenv('COMMUNICATION_PROVIDER','gemini');monkeypatch.delenv('GEMINI_API_KEY',raising=False)
    forbidden=MagicMock(side_effect=AssertionError('No provider construction while paused'))
    monkeypatch.setattr(GeminiProvider,'__init__',forbidden)
    with TestClient(createApp(settings)) as client:
        health=client.get('/api/health')
        assert health.status_code==200 and health.json()['inferenceEnabled'] is False
        for path in ('readerAnalysis','adaptResponse','improve','review'):
            result=client.post('/api/'+path,json={})
            assert result.status_code==503
            assert result.json()['detail']=='Live AI functionality is not yet activated.'
        assert client.get('/docs').status_code==404
    assert value.administer('status')['totalUsed']==0
    forbidden.assert_not_called()


def testPausedProviderGuardRejectsBeforeReservation(ledger):
    value,_,_=ledger
    control=BetaControl(BetaSettings(inferenceEnabled=False))
    control.usageLedger=value
    with pytest.raises(HTTPException) as e:control.beforeInference('{}')
    assert e.value.status_code==503 and value.administer('status')['totalUsed']==0
