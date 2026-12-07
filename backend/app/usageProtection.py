"""Provider-independent, durable inference admission. Stores counters, never messages."""
import argparse,hashlib,json,os,re
from dataclasses import dataclass
from datetime import timezone
from urllib.parse import urlparse
from fastapi import HTTPException


def positiveInteger(name,default,maximum=1000000000000,minimum=1):
    try:value=int(os.getenv(name,str(default)))
    except ValueError:raise ValueError('Invalid usage-limit configuration.') from None
    if not minimum<=value<=maximum:raise ValueError('Invalid usage-limit configuration.')
    return value



def usagePolicyHash(mode=None):
    """Accounting identity is independent of email fixtures and provider choice.

    Synthetic restriction is an explicit evaluation setting, never a consequence
    of enabling durable quotas. Migration uses configure and retains every count.
    """
    mode=mode if mode is not None else os.getenv('HOSTED_INPUT_MODE','general')
    if mode=='synthetic':
        from .hostedInputs import HostedInputPolicy
        return HostedInputPolicy().contentHash
    if mode!='general':raise ValueError('HOSTED_INPUT_MODE must be general or synthetic')
    return hashlib.sha256(b'ritmo-usage-admission-v1').hexdigest()

@dataclass(frozen=True)
class UsageSettings:
    databaseUrl: str
    scope: str
    dailyLimit: int=50
    totalLimit: int=200
    dailyBudgetMicros: int=0
    totalBudgetMicros: int=0
    requestCostCeilingMicros: int=0
    sslRootCert: str='system'
    endpointReservations: bool=False

    @classmethod
    def fromEnvironment(cls,confirmFunding=True,administration=False):
        # Direct owner connection is used only by explicit operator commands.
        # Runtime always retains its pooled connection and separate credentials.
        databaseUrl=(os.getenv('USAGE_DATABASE_DIRECT_URL') if administration else None) or os.getenv('USAGE_DATABASE_URL','')
        try:parsed=urlparse(databaseUrl)
        except ValueError:raise ValueError('A private PostgreSQL usage database URL is required.') from None
        if parsed.scheme not in {'postgres','postgresql'} or not parsed.hostname or parsed.fragment:
            raise ValueError('A private PostgreSQL usage database URL is required.')
        scope=os.getenv('USAGE_SCOPE','ritmo-educational-beta')
        if not re.fullmatch(r'[a-zA-Z0-9_-]{3,80}',scope):raise ValueError('Invalid usage scope.')
        daily=positiveInteger('USAGE_DAILY_LIMIT',50,1000000)
        total=positiveInteger('USAGE_TOTAL_LIMIT',200)
        dailyBudget=positiveInteger('USAGE_DAILY_BUDGET_MICROS',0,minimum=0)
        totalBudget=positiveInteger('USAGE_TOTAL_BUDGET_MICROS',0,minimum=0)
        ceiling=positiveInteger('USAGE_REQUEST_COST_CEILING_MICROS',0,minimum=0)
        endpointMode=os.getenv('USAGE_ENDPOINT_RESERVATIONS_ENABLED','false')
        if endpointMode not in {'true','false'}:raise ValueError('Invalid endpoint reservation configuration.')
        if endpointMode=='true' and ceiling!=20000:
            raise ValueError('Endpoint reservations require the reviewed 20000-micro maximum.')
        if ceiling==0:
            if dailyBudget or totalBudget:raise ValueError('Zero-cost mode requires zero monetary budgets.')
            if confirmFunding and os.getenv('USAGE_FREE_ONLY_CONFIRMED')!='true':raise ValueError('Confirm provider free-only account eligibility before inference.')
        else:
            if min(dailyBudget,totalBudget)<ceiling:raise ValueError('Monetary budgets must cover one bounded request.')
            if confirmFunding and os.getenv('USAGE_COST_BOUND_CONFIRMED')!='true':raise ValueError('A provider-enforced cost ceiling must be verified before funded inference.')
        return cls(databaseUrl,scope,daily,total,dailyBudget,totalBudget,ceiling,os.getenv('USAGE_SSL_ROOT_CERT','system'),endpointMode=='true')


schemaSql='''CREATE TABLE IF NOT EXISTS "ritmoUsageLedger" (
 "scope" text PRIMARY KEY, "schemaVersion" integer NOT NULL CHECK ("schemaVersion"=1),
 "policyHash" text NOT NULL, "dayDate" date NOT NULL,
 "dayUsed" bigint NOT NULL CHECK ("dayUsed">=0), "totalUsed" bigint NOT NULL CHECK ("totalUsed">=0),
 "dailyLimit" bigint NOT NULL CHECK ("dailyLimit">0), "totalLimit" bigint NOT NULL CHECK ("totalLimit">0),
 "dayReservedMicros" bigint NOT NULL CHECK ("dayReservedMicros">=0),
 "totalReservedMicros" bigint NOT NULL CHECK ("totalReservedMicros">=0),
 "dailyBudgetMicros" bigint NOT NULL CHECK ("dailyBudgetMicros">=0),
 "totalBudgetMicros" bigint NOT NULL CHECK ("totalBudgetMicros">=0),
 "costCeilingMicros" bigint NOT NULL CHECK ("costCeilingMicros">=0),
 "enabled" boolean NOT NULL DEFAULT true)'''

class UsageLedger:
    def __init__(self,settings,policyHash):self.settings=settings;self.policyHash=policyHash

    def connect(self):
        # No fallback to disk/memory: Render's filesystem is ephemeral. Verify TLS.
        import psycopg
        from psycopg.rows import dict_row
        connection=psycopg.connect(self.settings.databaseUrl,connect_timeout=5,
            sslmode='verify-full',sslrootcert=self.settings.sslRootCert,row_factory=dict_row)
        try:
            # Neon transaction pooling rejects startup `options`. LOCAL settings
            # belong to this transaction and cannot leak to another pooled user.
            connection.execute("SET LOCAL statement_timeout = '5s'")
            connection.execute("SET LOCAL lock_timeout = '5s'")
        except Exception:
            connection.close()
            raise
        return connection

    def load(self,connection,lock=False):
        row=connection.execute('SELECT * FROM "ritmoUsageLedger" WHERE "scope"=%s'+(' FOR UPDATE' if lock else ''),(self.settings.scope,)).fetchone()
        if not row or row['schemaVersion']!=1 or row['policyHash']!=self.policyHash:
            raise ValueError('Usage state missing or incompatible.')
        if row['costCeilingMicros']!=self.settings.requestCostCeilingMicros:
            raise ValueError('Funding configuration requires explicit ledger reconfiguration.')
        return row

    def verify(self):
        try:
            with self.connect() as connection:self.load(connection)
        except Exception:raise ValueError('Durable usage protection is unavailable or uninitialized; inference remains disabled.') from None

    def reserve(self,costMicros=None):
        try:
            cost=self.settings.requestCostCeilingMicros if costMicros is None else costMicros
            if type(cost) is not int or not 0<=cost<=self.settings.requestCostCeilingMicros:
                raise ValueError('Invalid reservation cost.')
            if self.settings.endpointReservations and cost not in {10000,20000}:
                raise ValueError('Unsupported endpoint reservation cost.')
            with self.connect() as connection:
                # Lock the single durable global row across processes/replicas. Read
                # DB time AFTER acquiring it, so midnight waiters cannot reset a
                # newer day's counter backwards. Commit BEFORE calling a provider.
                row=self.load(connection,lock=True)
                now=connection.execute('SELECT clock_timestamp() AS "utcNow"').fetchone()['utcNow'].astimezone(timezone.utc)
                today=now.date()
                if not row['enabled']:raise HTTPException(503,'Inference is paused by the operator.')
                if today<row['dayDate']:raise ValueError('Usage clock moved backwards.')
                used=row['dayUsed'] if row['dayDate']==today else 0
                reserved=row['dayReservedMicros'] if row['dayDate']==today else 0
                if (used>=min(row['dailyLimit'],self.settings.dailyLimit) or
                    row['totalUsed']>=min(row['totalLimit'],self.settings.totalLimit) or
                    reserved+cost>min(row['dailyBudgetMicros'],self.settings.dailyBudgetMicros) or
                    row['totalReservedMicros']+cost>min(row['totalBudgetMicros'],self.settings.totalBudgetMicros)):
                    raise HTTPException(429,'AI generation is temporarily paused because its usage allocation is exhausted. You can keep editing and reviewing your response. Try later or contact the operator.')
                updated=connection.execute('''UPDATE "ritmoUsageLedger" SET "dayDate"=%s,"dayUsed"=%s,
                    "totalUsed"="totalUsed"+1,"dayReservedMicros"=%s,
                    "totalReservedMicros"="totalReservedMicros"+%s WHERE "scope"=%s
                    RETURNING "totalUsed"''',
                    (today,used+1,reserved+cost,cost,self.settings.scope)).fetchone()
                if not updated or updated['totalUsed']!=row['totalUsed']+1:
                    raise ValueError('Usage reservation was not recorded.')
            # Exiting the connection context commits or raises. On uncertain
            # commit/transport failures no inference is attempted and no refund
            # or automatic retry can accidentally spend the same slot twice.
        except HTTPException:raise
        except Exception:raise HTTPException(503,'Durable usage protection is unavailable; no inference was started.') from None

    def administer(self,action):
        with self.connect() as connection:
            if action=='init':
                connection.execute(schemaSql)
                connection.execute('''INSERT INTO "ritmoUsageLedger" VALUES
                    (%s,1,%s,(clock_timestamp() AT TIME ZONE 'UTC')::date,0,0,%s,%s,0,0,%s,%s,%s,true)''',
                    (self.settings.scope,self.policyHash,self.settings.dailyLimit,self.settings.totalLimit,
                     self.settings.dailyBudgetMicros,self.settings.totalBudgetMicros,self.settings.requestCostCeilingMicros))
                # No upsert: an existing allocation must NEVER reset on deploy.
            elif action in {'pause','resume'}:
                if action=='resume':self.load(connection,lock=True)
                changed=connection.execute('UPDATE "ritmoUsageLedger" SET "enabled"=%s WHERE "scope"=%s RETURNING "enabled"',(action=='resume',self.settings.scope)).fetchone()
                if changed is None:raise ValueError('Missing usage state.')
            elif action=='configure':
                row=connection.execute('SELECT * FROM "ritmoUsageLedger" WHERE "scope"=%s FOR UPDATE',(self.settings.scope,)).fetchone()
                if not row or row['schemaVersion']!=1:raise ValueError('Missing usage state.')
                # Explicit operator funding/configuration change; preserve ALL counters.
                connection.execute('''UPDATE "ritmoUsageLedger" SET "policyHash"=%s,"dailyLimit"=%s,
                    "totalLimit"=%s,"dailyBudgetMicros"=%s,"totalBudgetMicros"=%s,
                    "costCeilingMicros"=%s WHERE "scope"=%s''',
                    (self.policyHash,self.settings.dailyLimit,self.settings.totalLimit,self.settings.dailyBudgetMicros,
                     self.settings.totalBudgetMicros,self.settings.requestCostCeilingMicros,self.settings.scope))
            elif action=='status':
                row=self.load(connection)
                return {key:row[key] for key in ['dayDate','dayUsed','totalUsed','dayReservedMicros','totalReservedMicros','dailyLimit','totalLimit','dailyBudgetMicros','totalBudgetMicros','enabled']}
            else:raise ValueError('Unknown usage administration action.')


def main():
    parser=argparse.ArgumentParser(description='Private operator-only durable usage administration; never an HTTP endpoint.')
    parser.add_argument('action',choices=['init','status','pause','resume','configure'])
    args=parser.parse_args()
    try:
        settings=UsageSettings.fromEnvironment(confirmFunding=args.action not in {'status','pause'},administration=True)
        result=UsageLedger(settings,usagePolicyHash()).administer(args.action)
    except Exception:parser.exit(1,'Usage administration failed. Check private configuration; existing usage was not reset. No connection details were printed.\n')
    if result:print(json.dumps(result,default=str))
    else:print('Usage configuration updated; no counters reset.')

if __name__=='__main__':main()
