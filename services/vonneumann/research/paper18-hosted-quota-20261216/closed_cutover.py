"""PREPARED service-only closed cutover; no remote call or private read on import.

Stages current eight closed variables, then ONE separately invoked current-source
serviceInstanceRedeploy. Never deploymentRedeploy/Restart, old-paper restoration,
another service, account/CLI setup, resource update or automatic retry.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
from uuid import UUID

ROOT=Path('/Users/redjester/Projects/Next/TheDashboard')
PRIVATE=ROOT/'ssl/paper18-hosted-preflight-20261216'
HELPER=ROOT/'scripts/dashboard-railway.py'
HELPER_SHA='c7d6a8b44b9a31718eb47540dc37619f0a7c26d4f31e7f1196cc0a4fd4031f6b'
PROJECT='38facb49-4de9-4d66-85aa-2861e0306dcf'
ENVIRONMENT='9bbe52c6-2305-467a-bf39-8d5e1a98e4e4'
SERVICE='8e78ad4b-1d8f-43e7-898a-3882ac5053d7'
BASELINE='60748965-98e6-45c2-80b0-d87f3718b8ba'
BASELINE_IMAGE='sha256:1ac6014a95ae8002fd4f0cda2672279f8314b6f8ea8875c40a582623b592927f'
CLOSED={'VN_SERVICE_MODE':'paper-v6-closed','VN_ENVIRONMENT':'production',
        'PYTHON_DOTENV_DISABLED':'1','VN_DOTENV_DISABLED':'1','PYTHONDONTWRITEBYTECODE':'1',
        'SUPABASE_URL':'https://fxpxsciltakyypunglzr.supabase.co',
        'VN_ALLOWED_ORIGINS':'https://the-dashboard-chi.vercel.app'}
PUBLISHABLE='SUPABASE_PUBLISHABLE_KEY'
VARIABLES='query ClosedVariables($p:String!,$e:String!,$s:String!){ variables(projectId:$p,environmentId:$e,serviceId:$s,unrendered:true) }'
DEPLOYMENT='query ClosedDeployment($id:String!){ deployment(id:$id){ id status projectId environmentId serviceId canRedeploy meta } }'
UPSERT='mutation ClosedVariables($input:VariableCollectionUpsertInput!){ variableCollectionUpsert(input:$input) }'
REDEPLOY='mutation ClosedService($serviceId:String!,$environmentId:String!){ serviceInstanceRedeploy(serviceId:$serviceId,environmentId:$environmentId) }'
LOGS={'closed-variables-attempt-original.json','closed-variables-outcome-original.json',
      'closed-redeploy-attempt-original.json','closed-redeploy-outcome-original.json'}


class Refused(RuntimeError):pass


def need(value,reason):
    if not value:raise Refused(reason)


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')


def fingerprint(value):return hashlib.sha256(canonical(value)).hexdigest()


def unique(items):
    result={}
    for key,value in items:
        need(key not in result,'duplicate_private_key');result[key]=value
    return result


def variable_map(value):
    need(type(value) is dict and len(value)<=128,'variable_map_shape')
    need(all(type(key) is str and re.fullmatch('[A-Z][A-Z0-9_]{0,127}',key)
        and type(item) is str and len(item.encode('utf-8'))<=65536 for key,item in value.items()),'variable_map_types')
    return value


def validate_maps(saved,desired):
    variable_map(saved);variable_map(desired)
    need(len(saved)==27 and not any(key.startswith('RAILWAY_') for key in saved),'saved_application_map')
    need(saved.get('VN_SERVICE_MODE')=='paper-v6' and saved.get('SUPABASE_URL')==CLOSED['SUPABASE_URL'],'saved_paper_scope')
    need(set(desired)==set(CLOSED)|{PUBLISHABLE} and all(desired[key]==value for key,value in CLOSED.items()),'desired_closed_map')
    need(type(saved.get(PUBLISHABLE)) is str and saved[PUBLISHABLE].startswith('sb_publishable_')
         and desired[PUBLISHABLE]==saved[PUBLISHABLE],'existing_publishable_required')
    return {'saved_sha256':fingerprint(saved),'desired_sha256':fingerprint(desired)}


class PrivateStore:
    def __init__(self):
        need(PRIVATE.resolve()==PRIVATE,'private_directory_path');info=PRIVATE.lstat()
        need(stat.S_ISDIR(info.st_mode) and info.st_uid==os.getuid()
             and stat.S_IMODE(info.st_mode)==0o700,'private_directory_metadata')
    def read(self,name):
        need(name in LOGS|{'saved-current-variables-private.json','desired-closed-variables-private.json'},'private_selector')
        path=PRIVATE/name;need(path.resolve(strict=True)==path,'private_file_path')
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as stream:
            before=os.fstat(stream.fileno())
            need(stat.S_ISREG(before.st_mode) and before.st_uid==os.getuid() and before.st_nlink==1
                 and stat.S_IMODE(before.st_mode)==0o600 and 0<before.st_size<=262144,'private_file_metadata')
            raw=stream.read(262145);after=os.fstat(stream.fileno())
        fields=lambda info:(info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns)
        need(len(raw)==before.st_size and fields(before)==fields(after)==fields(path.lstat()),'private_file_changed')
        return json.loads(raw,object_pairs_hook=unique)
    def write(self,name,value):
        need(name in LOGS,'private_output_selector');raw=canonical(value)+b'\n'
        need(len(raw)<=16384,'private_output_bound')
        fd=os.open(PRIVATE/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


class API:
    def __init__(self):
        need(HELPER.resolve()==HELPER,'helper_path')
        need(hashlib.sha256(HELPER.read_bytes()).hexdigest()==HELPER_SHA,'helper_source_pin')
        spec=importlib.util.spec_from_file_location('reviewed_closed_railway',HELPER)
        helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
        self.helper=helper;self._token=helper.token()
    def context(self):return self.helper.verify_service(self._token,expected_vcpus=0.5)
    def query(self,document,variables):return self.helper.query(self._token,document,variables)


def applications(api):
    raw=api.query(VARIABLES,{'p':PROJECT,'e':ENVIRONMENT,'s':SERVICE}).get('variables')
    variable_map(raw)
    return {key:value for key,value in raw.items() if not key.startswith('RAILWAY_')}


def deployment(api,identifier):
    need(type(identifier) is str and str(UUID(identifier))==identifier,'deployment_id')
    value=api.query(DEPLOYMENT,{'id':identifier}).get('deployment')
    need(type(value) is dict and (value.get('id'),value.get('projectId'),value.get('environmentId'),value.get('serviceId'))
         ==(identifier,PROJECT,ENVIRONMENT,SERVICE),'deployment_scope')
    need(type(value.get('status')) is str,'deployment_status')
    return value


def baseline(api):
    context=api.context()
    need(context['service']['latestDeployment']=={'id':BASELINE,'status':'SUCCESS'},'baseline_latest_changed')
    value=deployment(api,BASELINE)
    need(value.get('status')=='SUCCESS' and value.get('canRedeploy') is True
         and type(value.get('meta')) is dict and value['meta'].get('imageDigest')==BASELINE_IMAGE,'baseline_source_metadata')
    # Bind the actual immutable deployment/source metadata, not merely its
    # expected constants. Never print/copy the private meta object into output.
    return fingerprint(value)


def stage_closed(api,store,saved,desired):
    hashes=validate_maps(saved,desired);source_hash=baseline(api)
    need(applications(api)==saved,'application_preimage_changed')
    # Exclusive original precedes the first consequential API operation.
    store.write('closed-variables-attempt-original.json',{'state':'variables_dispatch_prepared',**hashes,
        'baseline':BASELINE,'source_metadata_sha256':source_hash,'application_counts':[27,8]})
    try:
        answer=api.query(UPSERT,{'input':{'projectId':PROJECT,'environmentId':ENVIRONMENT,
            'serviceId':SERVICE,'replace':True,'skipDeploys':True,'variables':desired}})
        need(answer.get('variableCollectionUpsert') is True,'variables_ack_refused')
        need(applications(api)==desired,'closed_readback_unresolved')
        need(baseline(api)==source_hash,'baseline_changed_after_staging')
    except BaseException:
        store.write('closed-variables-outcome-original.json',{'state':'variables_unknown',**hashes})
        raise Refused('variables_uncertain_stop_no_retry') from None
    store.write('closed-variables-outcome-original.json',{'state':'closed_variables_verified',**hashes,
        'source_metadata_sha256':source_hash})
    return {'staged_closed':True,'application_variables':8,'deployment_dispatched':False}


def redeploy_closed(api,store,saved,desired):
    hashes=validate_maps(saved,desired);staged=store.read('closed-variables-outcome-original.json')
    need(type(staged) is dict and staged.get('state')=='closed_variables_verified'
         and all(staged.get(key)==value for key,value in hashes.items()),'verified_staging_required')
    need(baseline(api)==staged.get('source_metadata_sha256') and applications(api)==desired,'closed_pre_dispatch_changed')
    store.write('closed-redeploy-attempt-original.json',{'state':'service_redeploy_prepared',**hashes,
        'baseline':BASELINE,'operation':'serviceInstanceRedeploy','exact_image_reuse_claim':False})
    try:
        answer=api.query(REDEPLOY,{'serviceId':SERVICE,'environmentId':ENVIRONMENT})
        need(answer.get('serviceInstanceRedeploy') is True,'redeploy_ack_refused')
    except BaseException:
        store.write('closed-redeploy-outcome-original.json',{'state':'redeploy_unknown','automatic_retry':False})
        raise Refused('redeploy_uncertain_stop_no_retry') from None
    store.write('closed-redeploy-outcome-original.json',{'state':'redeploy_acknowledged','runtime_proof_pending':True})
    return {'redeploy_acknowledged':True,'runtime_proof_pending':True,'exact_image_reuse_claim':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--preflight',action='store_true')
    action.add_argument('--stage-reviewed',action='store_true')
    action.add_argument('--deploy-reviewed',action='store_true')
    args=parser.parse_args();store=PrivateStore()
    saved=store.read('saved-current-variables-private.json');desired=store.read('desired-closed-variables-private.json')
    validate_maps(saved,desired);api=API()
    if args.preflight:
        baseline(api);need(applications(api)==saved,'application_preimage_changed')
        return {'preflight':True,'application_counts':[27,8],'mutations':0}
    return (stage_closed if args.stage_reviewed else redeploy_closed)(api,store,saved,desired)


if __name__=='__main__':
    try:print(json.dumps(main(),sort_keys=True))
    except BaseException as error:
        print(json.dumps({'ok':False,'fixed_reason':str(error) if type(error) is Refused else 'closed_cutover_failed',
            'automatic_retry':False,'raw_details_suppressed':True}));raise SystemExit(1)
