"""PREPARED PUBLIC diagnostic: first HTTP health under cooperative parser CPU.

No replay/input/source/provider fixture. ONE selected arm per authorization:
default same-loop; external-client requires a separate reviewed invocation.
Mount public /trial-code three frozen files and /diagnostic/{this file, exact
http_diagnostic.py reference}. /trial-input must be absent. No automatic retry.
"""
from __future__ import annotations

import asyncio
import hashlib
import importlib.util
import json
import logging
import os
from pathlib import Path
import socket
import sys
import time
import types

import trial

REFERENCE_SHA = '2b264c47e3331004b528559cab6c9017ba052197afe619d7ed1df8851e29f3f1'
LOAD_SECONDS, LOAD_TURNS, PARSES_PER_TURN = 30, 10000, 3


def reference():
    path=Path('/diagnostic/http_diagnostic.py')
    raw=path.read_bytes()
    trial.need(len(raw)==10056 and hashlib.sha256(raw).hexdigest()==REFERENCE_SHA,'http_reference_changed')
    module=types.ModuleType('verified_public_http_reference')
    # Execute only the verified held public code; the __main__ action is not run.
    exec(compile(raw,str(path),'exec'),module.__dict__)
    return module


def own_sites(error):
    sites=[];trace=error.__traceback__
    for _ in range(64):
        if trace is None:break
        code=trace.tb_frame.f_code
        if Path(code.co_filename).name=='http_cpu_diagnostic.py' and code.co_name.isidentifier():
            sites.append({'file':'http_cpu_diagnostic.py','function':code.co_name,'line':trace.tb_lineno})
        trace=trace.tb_next
    return sites[-8:]


async def parser_load(stop,stats):
    from vonneumann.market import provider_acquisition_v3 as acquisition
    payload=acquisition.canonical({'format':'public-cpu-scheduling-v1','market_data':False,
        'rows':[{'key':'chunk-'+str(index),'value':'0123456789abcdef'*24} for index in range(17)]})
    trial.need(0<len(payload)<=8192,'public_payload_bound')
    started=time.monotonic()
    stats.update({'payload_bytes':len(payload),'payload_sha256':hashlib.sha256(payload).hexdigest(),
        'parser_policy_sha256':acquisition.POLICY_SHA256,'passes_per_turn':PARSES_PER_TURN,
        'max_load_wall_seconds':LOAD_SECONDS,'max_turns':LOAD_TURNS,'turns':0,
        'parse_calls':0,'synchronous_turn_cpu_seconds':0.0,
        'method':'three canonical read_json passes then asyncio.sleep(0)',
        'equivalent_to_retained_restore':False,'private_or_market_payload':False})
    while stats['turns']<LOAD_TURNS and not stop.is_set() and time.monotonic()-started<LOAD_SECONDS:
        before=time.process_time()
        for _ in range(PARSES_PER_TURN):
            value=acquisition.read_json(payload,8192,exact=True)
            trial.need(value['format']=='public-cpu-scheduling-v1' and value['market_data'] is False,
                       'public_parser_changed')
        stats['synchronous_turn_cpu_seconds']+=time.process_time()-before
        stats['turns']+=1;stats['parse_calls']+=PARSES_PER_TURN
        await asyncio.sleep(0)
    stats['wall_seconds']=time.monotonic()-started
    stats['stopped_after_probe']=stop.is_set()
    return dict(stats)


async def same_loop_client(ref):
    import httpx
    started=time.monotonic()
    async with httpx.AsyncClient(trust_env=False,follow_redirects=False,timeout=60) as client:
        response=await client.get('http://127.0.0.1:8080/health')
        trial.need(response.status_code==200 and len(response.content)<=4096
            and response.headers.get('cache-control')=='no-store'
            and response.json().get('runtime',{}).get('sha256')==trial.RUNTIME_SHA,'cpu_health_response')
        return {'ok':True,'request_ordinal':1,'request_seconds':time.monotonic()-started,
                'status':200,'response_bytes':len(response.content),'connection_reused':False}


async def external_once(ref):
    try:
        result=await same_loop_client(ref)
        return {**result,'client_audit_counts':dict(ref.AUDIT)}
    except BaseException as error:
        return {'ok':False,'request_ordinal':1,'safe_exception_chain':ref.safe_chain(error),
                'diagnostic_sites':own_sites(error),'client_audit_counts':dict(ref.AUDIT)}


def external_client_main():
    """One public helper client in the parent's cgroup, not another server."""
    ref=reference()
    try:
        trial.need(not Path('/trial-input').exists(),'diagnostic_input_mount_forbidden')
        trial.cgroup_snapshot();ref.observe_audit();trial.guard_network()
        import uvloop
        result=uvloop.run(external_once(ref))
    except BaseException as error:
        result={'ok':False,'safe_exception_chain':ref.safe_chain(error),'diagnostic_sites':own_sites(error)}
    raw=json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'
    trial.need(len(raw)<=16384,'external_client_output_bound')
    sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()
    raise SystemExit(0 if result['ok'] else 1)


async def external_client(ref):
    command=("import sys;sys.path.insert(0,'/trial-code');sys.path.insert(0,'/diagnostic');"
             "import http_cpu_diagnostic;http_cpu_diagnostic.external_client_main()")
    process=await asyncio.create_subprocess_exec(sys.executable,'-I','-B','-c',command,
        stdin=asyncio.subprocess.DEVNULL,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
    try:
        stdout,stderr=await asyncio.wait_for(process.communicate(),68)
        trial.need(len(stdout)<=16384 and len(stderr)<=4096,'external_client_stream_bound')
        result=json.loads(stdout)
        trial.need(type(result) is dict and type(result.get('ok')) is bool,'external_client_schema')
        result['helper_exit']=process.returncode;result['helper_stderr_bytes']=len(stderr)
        trial.need(len(stderr)==0,'external_client_stderr')
        return result
    finally:
        if process.returncode is None:
            process.terminate()
            try:await asyncio.wait_for(process.wait(),2)
            except TimeoutError:process.kill();await asyncio.wait_for(process.wait(),2)


async def diagnose(ref,identity_info,mode):
    from vonneumann.server.paper_v6_api import create_app
    import httpx
    import uvicorn
    server=server_task=load_task=None;stop=asyncio.Event();stats={};stage='empty_server_start'
    client_result=None
    loop=asyncio.get_running_loop();previous_handler=loop.get_exception_handler()
    def loop_handler(_loop,context):
        ref.LOOP_ERRORS['events']+=1
        error=context.get('exception')
        if error is not None:
            name=type(error).__name__
            if name.isidentifier() and len(name)<=80:ref.LOOP_ERRORS[name]+=1
    loop.set_exception_handler(loop_handler)
    logger=logging.getLogger('uvicorn.error');old_level=logger.level
    old_handlers=tuple(logger.handlers);old_propagate=logger.propagate
    logger.handlers=[ref.SafeServerLog(level=logging.ERROR)];logger.propagate=False
    resources_before=ref.resources()
    try:
        async with asyncio.timeout(75):
            probe=socket.socket();probe.bind(('127.0.0.1',8080));probe.close()
            config=uvicorn.Config(create_app(None),host='127.0.0.1',port=8080,workers=1,
                loop='uvloop',lifespan='on',access_log=False,log_config=None,log_level='critical',
                timeout_graceful_shutdown=20,limit_concurrency=32)
            server=uvicorn.Server(config);server_task=asyncio.create_task(server.serve())
            logger.setLevel(logging.ERROR)
            while not server.started:
                if server_task.done():await server_task;raise trial.Refused('empty_http_server_stopped')
                await asyncio.sleep(.05)
            load_task=asyncio.create_task(parser_load(stop,stats))
            first_poll=time.monotonic()
            while time.monotonic()-first_poll<5:
                if load_task.done():await load_task
                await asyncio.sleep(.25)
            trial.need(not load_task.done() and stats.get('turns',0)>0,'public_load_not_active_at_probe')
            stage='first_get_health_under_public_parser_load'
            probe_turn_start=stats['turns']
            ref.emit('progress','first_request_begin',request_ordinal=1,client_mode=mode,
                load_snapshot=dict(stats),http_protocol=config.http_protocol_class.__name__,
                keepalive_server_seconds=config.timeout_keep_alive,
                keepalive_client_seconds=httpx.Limits().keepalive_expiry,health_timeout_seconds=60,
                server_started=server.started,audit_counts=dict(ref.AUDIT),private_inputs_opened=False)
            client_result=await (same_loop_client(ref) if mode=='same-loop' else external_client(ref))
            client_result['load_turns_during_request']=stats['turns']-probe_turn_start
            client_result['load_active_at_response']=not load_task.done()
            stop.set();await load_task;load_task=None
            stage='empty_server_shutdown';server.should_exit=True
            await asyncio.wait_for(server_task,25);server_task=None
            ref.emit('result','complete',ok=client_result['ok'],client_mode=mode,client=client_result,
                runtime=identity_info,public_parser_load=dict(stats),service_none=True,
                no_private_or_market_data=True,replayed_entries=0,provider_calls=0,retry_performed=False,
                server_errors=dict(ref.SERVER_ERRORS),loop_errors=dict(ref.LOOP_ERRORS),audit_counts=dict(ref.AUDIT),
                resources_before=resources_before,resources_after=ref.resources(),
                full_restore_equivalence_proven=False,external_helper_in_cgroup=mode=='external')
            return 0 if client_result['ok'] else 1
    except BaseException as error:
        stop.set()
        if load_task is not None and not load_task.done():
            await asyncio.wait({load_task},timeout=2)
        ref.emit('result',stage,ok=False,client_mode=mode,client=client_result,
            safe_exception_chain=ref.safe_chain(error),diagnostic_sites=own_sites(error),
            public_parser_load=dict(stats),service_none=True,no_private_or_market_data=True,
            replayed_entries=0,provider_calls=0,retry_performed=False,
            server_started=None if server is None else server.started,
            server_errors=dict(ref.SERVER_ERRORS),loop_errors=dict(ref.LOOP_ERRORS),audit_counts=dict(ref.AUDIT),
            resources_before=resources_before,resources_after=ref.resources(),
            full_restore_equivalence_proven=False,external_helper_in_cgroup=mode=='external')
        return 1
    finally:
        stop.set()
        if load_task is not None and not load_task.done():
            load_task.cancel();await asyncio.wait({load_task},timeout=2)
        if server is not None:server.should_exit=True
        if server_task is not None and not server_task.done():
            done,_=await asyncio.wait({server_task},timeout=25)
            if not done:server_task.cancel();await asyncio.wait({server_task},timeout=2)
        logger.handlers=list(old_handlers);logger.setLevel(old_level);logger.propagate=old_propagate
        loop.set_exception_handler(previous_handler)


def main():
    ref=reference()
    try:
        trial.need(not Path('/trial-input').exists(),'diagnostic_input_mount_forbidden')
        mode=os.environ.get('PUBLIC_HTTP_CPU_CLIENT','same-loop')
        trial.need(mode in ('same-loop','external'),'diagnostic_mode')
        for name,expected in ref.FROZEN.items():
            trial.need(hashlib.sha256((Path('/trial-code')/name).read_bytes()).hexdigest()==expected,
                       'diagnostic_frozen_code_mismatch')
        identity_info=trial.verify_runtime();trial.cgroup_snapshot()
        ref.observe_audit();trial.guard_network()
        import uvloop
        result=uvloop.run(diagnose(ref,identity_info,mode))
    except BaseException as error:
        if not ref.RESULT_SENT:
            ref.emit('result','setup',ok=False,safe_exception_chain=ref.safe_chain(error),
                     diagnostic_sites=own_sites(error),private_inputs_opened=False)
        result=1
    raise SystemExit(result)


if __name__=='__main__':
    main()
