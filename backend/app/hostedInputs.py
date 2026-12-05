"""Exact synthetic-source boundary for hosted evaluation, never a PII classifier."""
import hashlib,json
from pathlib import Path
from fastapi import HTTPException

class HostedInputPolicy:
    def __init__(self):
        try:
            raw=(Path(__file__).resolve().parent/'references'/'hostedSyntheticInputs.json').read_bytes()
            data=json.loads(raw)
            if type(data['version']) is not int or data['version']!=1 or not data['readerEmails'] or not data['responses']:raise ValueError()
            self.readerEmails=frozenset(data['readerEmails'])
            self.responses={x['originalDraft']:x['receivedEmail'] for x in data['responses']}
            if not all(isinstance(x,str) and x for x in self.readerEmails|self.responses.keys()):raise ValueError()
            if len(self.responses)!=len(data['responses']) or not all(isinstance(value,str) and value in self.readerEmails for value in self.responses.values()):raise ValueError()
            # Hash semantic JSON, not Windows/Linux checkout line endings. Exact
            # source-string contents are still part of the fingerprint.
            canonical=json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8')
            self.contentHash=hashlib.sha256(canonical).hexdigest()
        except (OSError,ValueError,KeyError,TypeError):raise ValueError('Hosted synthetic input policy unavailable.') from None

    def check(self,data):
        if not isinstance(data,dict):raise HTTPException(422,'Use the approved synthetic evaluation inputs.')
        if set(data)=={'receivedEmail'}:
            if isinstance(data['receivedEmail'],str) and data['receivedEmail'] in self.readerEmails:return
        elif 'originalDraft' in data and set(data)<={'originalDraft','audience','receivedEmail','targetStyle','communicationMode','clarifications','improvedDraft'}:
            original=data.get('originalDraft')
            audience=data.get('audience',{})
            if (isinstance(original,str) and original in self.responses and
                data.get('receivedEmail','') in ('',self.responses[original]) and
                isinstance(audience,dict) and audience.get('group')=='Reader' and
                set(audience)<= {'group','technicalBackground','preferences','communicationObjectives','requiredDetails'} and
                all(not audience.get(k) for k in ['technicalBackground','preferences','communicationObjectives','requiredDetails']) and
                not data.get('clarifications') and data.get('communicationMode','shared')=='shared' and
                data.get('targetStyle') in (None,'Expressive','Amiable','Driver','Analytical')):
                return
        raise HTTPException(422,'Hosted evaluation accepts approved synthetic source messages only; personal or custom source inputs are not allowed.')

    def checkCloud(self,requestData):
        try:data=json.loads(requestData)
        except (ValueError,TypeError):raise HTTPException(422,'Use the approved synthetic evaluation inputs.') from None
        # Optional model review transmits edited output; it is not part of hosted evaluation.
        if isinstance(data,dict) and 'improvedDraft' in data:raise HTTPException(403,'Additional model review is disabled for hosted evaluation.')
        self.check(data)
