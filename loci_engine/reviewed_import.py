"""Reviewed claims only: pure planning plus opt-in authorized, resumable apply.

No source files are read. A hash is provenance supplied by a reviewer, not proof
that this module inspected the source. No parsing of raw exports or embeddings.
"""
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import math
import re
import time
from .tenant_access import AccessDenied


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)


def hashed(value):return hashlib.sha256(canonical(value).encode()).hexdigest()


@dataclass(frozen=True)
class ImportPermit:
    principal: str
    workspace: str
    scope: str
    packet_sha256: str
    reviewer_ref: str
    consent_ref: str
    expires_at: float
    revoked: bool = False


class ImportInterrupted(RuntimeError):
    def __init__(self, completed):
        super().__init__('import interrupted; prior records retained, resume exact packet')
        self.completed=tuple(completed)


def plan(packet):
    """Validate reviewed assertions and return immutable-by-serialization plan.

    No identity lookup or filesystem I/O. Owner labels remain untrusted until
    compared with a verified identity and exact trusted review permit at apply.
    """
    fields={'owner','workspace','scope','review_status','reviewer_ref','consent_ref','claims'}
    if type(packet) is not dict or set(packet)!=fields:raise ValueError('invalid packet fields')
    if packet['review_status']!='approved' or packet['scope'] not in ('work','personal'):
        raise ValueError('pending/unknown/excluded scope rejected')
    for name in ('owner','workspace','reviewer_ref','consent_ref'):
        if type(packet[name]) is not str or not 1<=len(packet[name])<=128 or not re.fullmatch(r'[A-Za-z0-9_.:@-]+',packet[name]):raise ValueError('explicit bounded reference required')
    claims=packet['claims']
    if type(claims) is not list or not 1<=len(claims)<=100:raise ValueError('bounded claim list required')
    rows=[];seen=set()
    for claim in claims:
        if type(claim) is not dict or set(claim)!={'source_sha256','json_pointer','text','event_time','observed_time','expected_parent'}:raise ValueError('invalid claim fields')
        if type(claim['source_sha256']) is not str or not re.fullmatch('[0-9a-f]{64}',claim['source_sha256']):raise ValueError('source hash required')
        pointer=claim['json_pointer']
        if type(pointer) is not str or len(pointer)>1024 or (pointer and not pointer.startswith('/')) or re.search(r'~(?![01])',pointer):raise ValueError('valid JSON pointer required')
        if type(claim['text']) is not str or not 1<=len(claim['text'])<=16000:raise ValueError('bounded reviewed text required')
        for name in ('event_time','observed_time'):
            value=claim[name]
            if name=='event_time' and value is None:continue
            if type(value) is not str:raise ValueError('explicit timestamp required')
            stamp=datetime.fromisoformat(value.replace('Z','+00:00'))
            if stamp.utcoffset() is None:raise ValueError('timezone required')
        parent=claim['expected_parent']
        if parent is not None and (type(parent) is not str or not re.fullmatch('[0-9a-f]{32}',parent)):raise ValueError('invalid parent')
        record_id='claim:'+hashed([claim['source_sha256'],pointer])
        if record_id in seen:raise ValueError('duplicate source anchor')
        seen.add(record_id)
        value=canonical({k:v for k,v in claim.items() if k!='expected_parent'} | {k:packet[k] for k in ('owner','workspace','scope','reviewer_ref','consent_ref')})
        rows.append({'record_id':record_id,'value':value,'expected_parent':parent})
    return {'packet_sha256':hashed(packet),'records':rows}


class ReviewedImporter:
    def __init__(self, access, *, authorize_import, clock=time.time):
        if not callable(authorize_import):raise TypeError('trusted import authorizer required')
        self.access,self.authorize_import,self.clock=access,authorize_import,clock

    def apply(self, credential, packet):
        # Snapshot mutable caller input; callbacks cannot change the authorized payload.
        packet=json.loads(canonical(packet));prepared=plan(packet);done=[]
        def admission():
            identity=self.access.authorized_identity(credential,packet['workspace'],packet['scope'],'import')
            if identity.principal!=packet['owner']:raise AccessDenied('source owner mismatch')
            permit=self.authorize_import(identity,prepared['packet_sha256'])
            now=self.clock()
            if (type(permit) is not ImportPermit or permit.principal!=identity.principal
                    or permit.workspace!=identity.workspace or permit.scope!=identity.scope
                    or permit.packet_sha256!=prepared['packet_sha256']
                    or permit.reviewer_ref!=packet['reviewer_ref'] or permit.consent_ref!=packet['consent_ref']
                    or permit.revoked is not False or type(permit.expires_at) not in (int,float)
                    or type(now) not in (int,float) or not math.isfinite(now)
                    or not math.isfinite(permit.expires_at) or permit.expires_at<=now):
                raise AccessDenied('current exact import permit required')
            return identity
        try:
            for row in prepared['records']:
                identity=admission()
                history=self.access.history(credential,identity.workspace,identity.scope,row['record_id'],expected_identity=identity)
                if history and history[-1]['value']==row['value']:
                    done.append((row['record_id'],'unchanged'));continue
                parent=history[-1]['revision_id'] if history else None
                if parent!=row['expected_parent']:raise AccessDenied('correction requires current explicit parent')
                if admission()!=identity:raise AccessDenied('identity changed')
                revision=self.access.put(credential,identity.workspace,identity.scope,row['record_id'],row['value'],expected_parent=parent,expected_identity=identity)
                done.append((row['record_id'],revision))
        except Exception as exc:
            raise ImportInterrupted(done) from exc
        return done
