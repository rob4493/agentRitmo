"""Explicit operator-only PostgreSQL verification. No AI provider import/inference.
Use an isolated Neon test database/branch with owner permissions, never a paid service.
Test rows are retained for inspection; no live allocation is reset or deleted.
"""
import argparse,json,os,socket,subprocess,sys,time,uuid
from urllib.request import urlopen
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from fastapi import HTTPException
from app.usageProtection import usagePolicyHash
from app.usageProtection import UsageSettings,UsageLedger


def validateTestConnections(pooledUrl,directUrl,productionUrl):
    def endpoint(url):
        return (urlparse(url).hostname or '').replace('-pooler.','.')
    testEndpoint=endpoint(pooledUrl)
    if not testEndpoint or testEndpoint!=endpoint(directUrl):
        raise ValueError('Test pooled and direct connections must target the same isolated endpoint.')
    if productionUrl and testEndpoint==endpoint(productionUrl):
        raise ValueError('Test and production connections must use different endpoints.')


def verifyBackendRestarts(ledger,directUrl):
    """Start two fresh loopback-only API processes; no model endpoint is called."""
    before=ledger.administer('status')
    childEnvironment={**os.environ,'BETA_ENABLED':'false','USAGE_PROTECTION_ENABLED':'false',
        'COMMUNICATION_PROVIDER':'ollama','OLLAMA_MODEL':'qwen3.5:4b','RENDER':'false',
        'USAGE_DATABASE_URL':ledger.settings.databaseUrl,'USAGE_DATABASE_DIRECT_URL':directUrl,
        'USAGE_SCOPE':ledger.settings.scope,'USAGE_DAILY_LIMIT':'10','USAGE_TOTAL_LIMIT':'10',
        'USAGE_REQUEST_COST_CEILING_MICROS':'5','USAGE_DAILY_BUDGET_MICROS':'10',
        'USAGE_TOTAL_BUDGET_MICROS':'10'}
    program="""import os,uvicorn
from app.main import createApp
from app.betaSecurity import BetaSettings
from app.usageProtection import UsageSettings
settings=BetaSettings(enabled=True,accessMode='public',usage=UsageSettings.fromEnvironment(confirmFunding=False))
uvicorn.run(createApp(settings),host='127.0.0.1',port=int(os.environ['USAGE_VERIFY_PORT']),access_log=False,log_level='critical')
"""
    for _ in range(2):
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        process=subprocess.Popen([sys.executable,'-c',program],env={**childEnvironment,'USAGE_VERIFY_PORT':str(port)},
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            deadline=time.monotonic()+20
            while True:
                if process.poll() is not None:raise ValueError('Isolated backend failed startup')
                try:
                    with urlopen('http://127.0.0.1:'+str(port)+'/api/health',timeout=1) as response:
                        health=json.loads(response.read())
                    if health.get('status')!='ok':raise ValueError('Backend health failed')
                    break
                except OSError:
                    if time.monotonic()>=deadline:raise ValueError('Isolated backend startup timed out')
                    time.sleep(0.2)
        finally:
            process.terminate()
            try:process.wait(timeout=5)
            except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
        if ledger.administer('status')!=before:raise ValueError('Backend restart changed aggregate state')


def verify():
    parser=argparse.ArgumentParser()
    parser.add_argument('--database-test-approved',action='store_true')
    args=parser.parse_args()
    if not args.database_test_approved or not os.getenv('USAGE_TEST_DATABASE_URL'):
        parser.exit(2,'Explicit isolated database-test approval and USAGE_TEST_DATABASE_URL are required. No AI calls are made.\n')
    scope='verification-'+uuid.uuid4().hex
    settings=UsageSettings(os.environ['USAGE_TEST_DATABASE_URL'],scope,dailyLimit=3,totalLimit=5,sslRootCert=os.getenv('USAGE_SSL_ROOT_CERT','system'))
    directUrl=os.getenv('USAGE_TEST_DATABASE_DIRECT_URL',settings.databaseUrl)
    try:validateTestConnections(settings.databaseUrl,directUrl,os.getenv('USAGE_DATABASE_URL',''))
    except ValueError:parser.exit(2,'Test connections must share an isolated endpoint distinct from production. No database test was run.\n')
    ledger=UsageLedger(settings,usagePolicyHash())
    phase='initialization'
    try:
        UsageLedger(replace(settings,databaseUrl=directUrl),ledger.policyHash).administer('init')
        phase='tls'
        with ledger.connect() as connection:
            if not connection.pgconn.ssl_in_use:raise ValueError('Client TLS was not negotiated')
            tls=connection.execute('SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()').fetchone()
            # Neon terminates client TLS at its proxy; pg_stat_ssl describes
            # the internal proxy/backend leg, not our verified client socket.
            if tls is None:raise ValueError('TLS metadata unavailable')
        def attempt(_):
            try:UsageLedger(settings,ledger.policyHash).reserve();return 200
            except HTTPException as error:return error.status_code
        phase='concurrency'
        with ThreadPoolExecutor(max_workers=8) as pool:outcomes=list(pool.map(attempt,range(24)))
        if outcomes.count(200)!=3 or any(x not in (200,429) for x in outcomes):raise ValueError('Concurrent admission check failed')
        phase='reconnect'
        reconnect=UsageLedger(settings,ledger.policyHash);reconnect.verify()
        if reconnect.administer('status')['totalUsed']!=3:raise ValueError('Reconnect state mismatch')
        # A separate interpreter proves state is not retained in a Python object.
        # Secrets are inherited via environment, never placed in process arguments.
        childEnvironment={**os.environ,'USAGE_DATABASE_URL':settings.databaseUrl,
            'USAGE_DATABASE_DIRECT_URL':directUrl,'USAGE_SCOPE':scope,'USAGE_DAILY_LIMIT':'3','USAGE_TOTAL_LIMIT':'5',
            'USAGE_REQUEST_COST_CEILING_MICROS':'0','USAGE_DAILY_BUDGET_MICROS':'0',
            'USAGE_TOTAL_BUDGET_MICROS':'0'}
        phase='separateProcess'
        child=subprocess.run([sys.executable,'-m','app.usageProtection','status'],
            env=childEnvironment,capture_output=True,text=True,timeout=20)
        if child.returncode or json.loads(child.stdout)['totalUsed']!=3:
            raise ValueError('Separate-process persistence check failed')
        phase='pauseAndRollover'
        reconnect.administer('pause')
        if attempt(None)!=503:raise ValueError('Pause did not block admission')
        reconnect.administer('resume')
        with reconnect.connect() as connection:
            connection.execute('''UPDATE "ritmoUsageLedger" SET "dayDate"=(clock_timestamp() AT TIME ZONE 'UTC')::date-1
                WHERE "scope"=%s''',(scope,))
        reconnect.reserve();reconnect.reserve()
        if attempt(None)!=429 or reconnect.administer('status')['totalUsed']!=5:raise ValueError('Daily rollover/lifetime check failed')
        phase='budget'
        funded=UsageLedger(replace(settings,dailyLimit=10,totalLimit=10,requestCostCeilingMicros=5,dailyBudgetMicros=10,totalBudgetMicros=10),ledger.policyHash)
        funded.administer('configure')
        if funded.administer('status')['totalUsed']!=5:raise ValueError('Configuration reset state')
        funded.reserve();funded.reserve()
        try:funded.reserve()
        except HTTPException as error:
            if error.status_code!=429:raise
        else:raise ValueError('Monetary reservation cap failed')
        phase='backendRestart'
        verifyBackendRestarts(funded,directUrl)
        print(json.dumps({'status':'passed','testScope':scope,'aiCalls':0,'concurrencyRequests':24,
            'initialAdmitted':3,'initialDenied':21,'tlsVerified':True,'backendLegSsl':tls['ssl'],'separateProcessPersistence':True,'backendRestartCycles':2,'finalCounters':funded.administer('status'),
            'limit':'Local isolated backend restarts verified; Render redeploy and provider billing remain separate.'},default=str))
    except Exception:
        parser.exit(1,'PostgreSQL verification failed at '+phase+'; do not claim readiness. No credential/connection detail was printed. Test rows may remain.\n')

if __name__=='__main__':verify()
