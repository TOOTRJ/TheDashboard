"""Pure one-shot cutover fault tests; no snapshots, token, API or network read."""
from __future__ import annotations

from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('synthetic_closed_cutover',HERE/'closed_cutover.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)


def maps():
    saved={**c.CLOSED,'VN_SERVICE_MODE':'paper-v6',c.PUBLISHABLE:'sb_publishable_SYNTHETIC'}
    for index in range(19):saved['SYNTHETIC_PRIVATE_'+str(index)]='DO_NOT_PRINT'
    desired={**c.CLOSED,c.PUBLISHABLE:saved[c.PUBLISHABLE]}
    return saved,desired


class Store:
    def __init__(self):self.records={};self.calls=[]
    def write(self,name,value):
        self.calls.append(name)
        if name in self.records:raise FileExistsError('synthetic_latch')
        self.records[name]=deepcopy(value)
    def read(self,name):return deepcopy(self.records[name])


class API:
    def __init__(self,saved):
        self.current=deepcopy(saved);self.calls=[];self.writes=[]
        self.latest={'id':c.BASELINE,'status':'SUCCESS'};self.fail=None;self.readback_bad=False
        self.lost_reply=None;self.redeploy_submitted=False
        self.deployment={'id':c.BASELINE,'status':'SUCCESS','projectId':c.PROJECT,
            'environmentId':c.ENVIRONMENT,'serviceId':c.SERVICE,'canRedeploy':True,
            'meta':{'imageDigest':c.BASELINE_IMAGE,'private_unknown':'DO_NOT_PRINT'}}
    def context(self):self.calls.append('verify');return {'service':{'latestDeployment':deepcopy(self.latest)}}
    def query(self,document,variables):
        self.calls.append(document)
        if document==c.DEPLOYMENT:return {'deployment':deepcopy(self.deployment)}
        if document==c.VARIABLES:
            result={**self.current,**{'RAILWAY_GENERATED_'+str(n):'PLATFORM' for n in range(11)}}
            if self.readback_bad and self.writes:result['BAD_READBACK']='DO_NOT_PRINT'
            return {'variables':result}
        self.writes.append((document,deepcopy(variables)))
        if self.fail==document:raise OSError('SENSITIVE_PROVIDER_ERROR_DO_NOT_PRINT')
        if document==c.UPSERT:
            self.current=deepcopy(variables['input']['variables'])
            if self.lost_reply==document:raise OSError('SENSITIVE_LOST_ACK')
            return {'variableCollectionUpsert':True}
        if document==c.REDEPLOY:
            self.redeploy_submitted=True
            if self.lost_reply==document:raise OSError('SENSITIVE_LOST_ACK')
            return {'serviceInstanceRedeploy':True}
        raise AssertionError('unexpected_operation')


class ClosedCutover(unittest.TestCase):
    def test_exact27to8_and_existing_publishable_key_required(self):
        saved,desired=maps();before=deepcopy((saved,desired))
        result=c.validate_maps(saved,desired)
        self.assertEqual(set(result),{'saved_sha256','desired_sha256'});self.assertEqual((saved,desired),before)
        desired[c.PUBLISHABLE]='sb_publishable_OTHER_PROJECT'
        with self.assertRaises(c.Refused):c.validate_maps(saved,desired)

    def test_desired_secret_extra_platform_or_wrong_scope_refuses(self):
        for key,value in (('JUPITER_API_KEY','SYNTHETIC'),('RAILWAY_TOKEN','SYNTHETIC'),
                          ('VN_SERVICE_MODE','paper-v6'),('SUPABASE_URL','https://other.invalid')):
            saved,desired=maps();desired[key]=value
            with self.subTest(key=key),self.assertRaises(c.Refused):c.validate_maps(saved,desired)

    def test_stage_latch_precedes_one_exact_service_only_upsert(self):
        saved,desired=maps();api=API(saved);store=Store()
        original=api.query
        def guarded(document,variables):
            if document==c.UPSERT:self.assertIn('closed-variables-attempt-original.json',store.records)
            return original(document,variables)
        api.query=guarded
        result=c.stage_closed(api,store,saved,desired)
        self.assertEqual(result,{'staged_closed':True,'application_variables':8,'deployment_dispatched':False})
        self.assertEqual(len(api.writes),1)
        self.assertEqual(api.writes[0],(c.UPSERT,{'input':{'projectId':c.PROJECT,'environmentId':c.ENVIRONMENT,
            'serviceId':c.SERVICE,'replace':True,'skipDeploys':True,'variables':desired}}))
        self.assertNotIn('RAILWAY_GENERATED_0',api.writes[0][1]['input']['variables'])
        self.assertNotIn('DO_NOT_PRINT',c.canonical(store.records).decode())

    def test_preimage_change_blocks_before_latch_and_any_mutation(self):
        saved,desired=maps();api=API(saved);store=Store();api.current['SYNTHETIC_PRIVATE_0']='changed'
        with self.assertRaises(c.Refused):c.stage_closed(api,store,saved,desired)
        self.assertEqual(store.records,{});self.assertEqual(api.writes,[])

    def test_wrong_deployment_scope_latest_image_or_redeploy_flag_refuses(self):
        for field,value in (('serviceId','other'),('status','FAILED'),('canRedeploy',False),
                            ('meta',{'imageDigest':'sha256:'+'0'*64})):
            saved,desired=maps();api=API(saved);store=Store();api.deployment[field]=value
            with self.subTest(field=field),self.assertRaises(c.Refused):c.stage_closed(api,store,saved,desired)
            self.assertEqual(api.writes,[])
        saved,desired=maps();api=API(saved);api.latest['id']='00000000-0000-0000-0000-000000000000'
        with self.assertRaises(c.Refused):c.stage_closed(api,Store(),saved,desired)

    def test_unknown_variable_response_retains_latch_and_never_retries(self):
        saved,desired=maps();api=API(saved);store=Store();api.fail=c.UPSERT
        with self.assertRaisesRegex(c.Refused,'variables_uncertain_stop_no_retry'):
            c.stage_closed(api,store,saved,desired)
        self.assertEqual(len(api.writes),1)
        self.assertEqual(store.records['closed-variables-outcome-original.json']['state'],'variables_unknown')
        api.fail=None
        with self.assertRaises(FileExistsError):c.stage_closed(api,store,saved,desired)
        self.assertEqual(len(api.writes),1)

    def test_bad_readback_cannot_qualify_redeploy(self):
        saved,desired=maps();api=API(saved);store=Store();api.readback_bad=True
        with self.assertRaises(c.Refused):c.stage_closed(api,store,saved,desired)
        with self.assertRaises(c.Refused):c.redeploy_closed(api,store,saved,desired)
        self.assertEqual([document for document,_ in api.writes],[c.UPSERT])

    def test_redeploy_uses_current_service_only_after_verified8map(self):
        saved,desired=maps();api=API(saved);store=Store();c.stage_closed(api,store,saved,desired)
        result=c.redeploy_closed(api,store,saved,desired)
        self.assertTrue(result['runtime_proof_pending']);self.assertFalse(result['exact_image_reuse_claim'])
        self.assertEqual(api.writes[-1],(c.REDEPLOY,{'serviceId':c.SERVICE,'environmentId':c.ENVIRONMENT}))
        self.assertNotIn('deploymentRedeploy',c.REDEPLOY);self.assertNotIn('deploymentRestart',c.REDEPLOY)
        with self.assertRaises(FileExistsError):c.redeploy_closed(api,store,saved,desired)
        self.assertEqual(len(api.writes),2)

    def test_unknown_redeploy_stops_without_resending_or_restoring_paper(self):
        saved,desired=maps();api=API(saved);store=Store();c.stage_closed(api,store,saved,desired)
        api.fail=c.REDEPLOY
        with self.assertRaisesRegex(c.Refused,'redeploy_uncertain_stop_no_retry'):
            c.redeploy_closed(api,store,saved,desired)
        self.assertEqual(store.records['closed-redeploy-outcome-original.json']['state'],'redeploy_unknown')
        api.fail=None
        with self.assertRaises(FileExistsError):c.redeploy_closed(api,store,saved,desired)
        self.assertEqual(len(api.writes),2);self.assertEqual(api.current,desired)

    def test_staged_snapshot_or_current_map_drift_blocks_second_mutation(self):
        saved,desired=maps();api=API(saved);store=Store();c.stage_closed(api,store,saved,desired)
        api.current['SYNTHETIC_EXTRA']='unknown'
        with self.assertRaises(c.Refused):c.redeploy_closed(api,store,saved,desired)
        self.assertEqual(len(api.writes),1)

    def test_actual_deployment_meta_drift_blocks_redeploy_even_when_image_matches(self):
        saved,desired=maps();api=API(saved);store=Store();c.stage_closed(api,store,saved,desired)
        api.deployment['meta']['new_source_metadata']='changed'
        self.assertEqual(api.deployment['meta']['imageDigest'],c.BASELINE_IMAGE)
        with self.assertRaises(c.Refused):c.redeploy_closed(api,store,saved,desired)
        self.assertEqual(len(api.writes),1)

    def test_variable_lost_reply_after_effect_never_repeats_or_deploys(self):
        saved,desired=maps();api=API(saved);store=Store();api.lost_reply=c.UPSERT
        with self.assertRaisesRegex(c.Refused,'variables_uncertain_stop_no_retry'):
            c.stage_closed(api,store,saved,desired)
        self.assertEqual(api.current,desired);self.assertEqual(len(api.writes),1)
        api.lost_reply=None
        with self.assertRaises(c.Refused):c.stage_closed(api,store,saved,desired)
        with self.assertRaises(c.Refused):c.redeploy_closed(api,store,saved,desired)
        self.assertEqual(len(api.writes),1)

    def test_redeploy_lost_reply_after_submission_never_resends(self):
        saved,desired=maps();api=API(saved);store=Store();c.stage_closed(api,store,saved,desired)
        api.lost_reply=c.REDEPLOY
        with self.assertRaisesRegex(c.Refused,'redeploy_uncertain_stop_no_retry'):
            c.redeploy_closed(api,store,saved,desired)
        self.assertTrue(api.redeploy_submitted);self.assertEqual(len(api.writes),2)
        api.lost_reply=None
        with self.assertRaises(FileExistsError):c.redeploy_closed(api,store,saved,desired)
        self.assertEqual(len(api.writes),2)


if __name__=='__main__':unittest.main()
