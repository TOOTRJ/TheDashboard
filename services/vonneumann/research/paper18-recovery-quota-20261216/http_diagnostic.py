"""PREPARED ONLY: one empty-service FIRST local HTTP request, no replay.

Root must authorize execution separately. Mount unchanged measured public
adapter/trial/runtime-manifest as /trial-code (exact three names), and THIS file
separately as /diagnostic/http_diagnostic.py. Never mount /trial-input or secrets.
No dataset, source fixture, provider, current writer or cloud operation exists.
"""
from __future__ import annotations

import asyncio
from collections import Counter
import hashlib
import json
import logging
from pathlib import Path
import re
import socket
import sys
import time

import trial

FROZEN = {
    'trial.py': 'c52c11fb005591610a5d8d1f651ebfcf4bc8f43d6462f8da22914476a7bc86cb',
    'adapter.py': '905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0',
    'runtime-manifest.json': '8156895121d63c140e457b6b2b640522ad29cd9959a097416d7030093c2efbb8',
}
STARTED = time.monotonic()
OUTPUT_BYTES = 0
RESULT_SENT = False
AUDIT = Counter()
SERVER_ERRORS = Counter()
LOOP_ERRORS = Counter()


def emit(kind, stage, **value):
    global OUTPUT_BYTES, RESULT_SENT
    trial.need(not RESULT_SENT, 'diagnostic_result_already_emitted')
    raw = json.dumps({'event': kind, 'stage': stage,
        'elapsed_seconds': time.monotonic()-STARTED, **value}, sort_keys=True,
        separators=(',', ':'), allow_nan=False).encode()+b'\n'
    trial.need(len(raw)<=32768 and OUTPUT_BYTES+len(raw)<=65536, 'diagnostic_output_bound')
    OUTPUT_BYTES += len(raw)
    if kind=='result': RESULT_SENT=True
    sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()


def safe_chain(error):
    """Only exception classes, numeric errno and public code sites; no messages."""
    values=[];seen=set()
    while error is not None and id(error) not in seen and len(values)<8:
        seen.add(id(error));kind=type(error).__name__
        if not kind.isidentifier() or len(kind)>80:kind='Exception'
        item={'type':kind};number=getattr(error,'errno',None)
        if type(number) is int and -4096<=number<=4096:item['errno']=number
        sites=[];trace=error.__traceback__;steps=0
        while trace is not None and steps<64:
            code=trace.tb_frame.f_code;file=code.co_filename;name=Path(file).name
            allowed=(name in ('http_diagnostic.py','trial.py','adapter.py')
                or file.startswith('/app/vonneumann/')
                or any(file.startswith('/usr/local/lib/python3.12/site-packages/'+prefix)
                    for prefix in ('httpx/','httpcore/','anyio/','uvicorn/','starlette/','fastapi/')))
            if allowed and re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,95}',code.co_name):
                sites.append({'file':name,'function':code.co_name,'line':trace.tb_lineno})
            trace=trace.tb_next;steps+=1
        item['sites']=sites[-6:];values.append(item)
        error=error.__cause__ if error.__cause__ is not None else error.__context__
    return values


def observe_audit():
    """Observation only. The frozen guard is installed after this hook unchanged."""
    def observer(name,args):
        if name in ('socket.connect','socket.connect_ex','socket.bind'):
            AUDIT[name]+=1
            address=args[1] if len(args)>1 else None
            if not (type(address) is tuple and address[:2]==('127.0.0.1',8080)):
                AUDIT['predicted_destination_refusal']+=1
        elif name=='socket.getaddrinfo':
            AUDIT[name]+=1
            if not (args and args[0]=='127.0.0.1'):
                AUDIT['predicted_dns_refusal']+=1
        elif name in ('socket.gethostbyname','socket.gethostbyaddr'):
            AUDIT[name]+=1;AUDIT['predicted_dns_refusal']+=1
    sys.addaudithook(observer)


class SafeServerLog(logging.Handler):
    def emit(self, record):
        # Do not format record.msg, record.args, exc_text or any context/locals.
        SERVER_ERRORS['error_records']+=1
        if record.exc_info and record.exc_info[1] is not None:
            name=type(record.exc_info[1]).__name__
            if name.isidentifier() and len(name)<=80:SERVER_ERRORS[name]+=1


def resources():
    try:return trial.cgroup_snapshot()
    except Exception:return None


async def diagnose(identity_info):
    from vonneumann.server.paper_v6_api import create_app
    import httpx
    import uvicorn
    server=task=None;stage='empty_server_start';success=False
    loop=asyncio.get_running_loop();previous_handler=loop.get_exception_handler()
    def safe_loop_handler(_loop,context):
        LOOP_ERRORS['events']+=1
        error=context.get('exception')
        if error is not None:
            name=type(error).__name__
            if name.isidentifier() and len(name)<=80:LOOP_ERRORS[name]+=1
    loop.set_exception_handler(safe_loop_handler)
    error_logger=logging.getLogger('uvicorn.error');old_level=error_logger.level
    old_propagate=error_logger.propagate;old_handlers=tuple(error_logger.handlers)
    handler=SafeServerLog(level=logging.ERROR)
    # Sole diagnostic difference: observe ERROR counts without formatting data.
    # The frozen trial suppressed this logger at CRITICAL; HTTP settings stay same.
    error_logger.handlers=[handler];error_logger.propagate=False
    before=resources()
    try:
        async with asyncio.timeout(75):
            probe=socket.socket();probe.bind(('127.0.0.1',8080));probe.close()
            app=create_app(None)
            config=uvicorn.Config(app,host='127.0.0.1',port=8080,workers=1,
                loop='uvloop',lifespan='on',access_log=False,log_config=None,log_level='critical',
                timeout_graceful_shutdown=20,limit_concurrency=32)
            server=uvicorn.Server(config)
            task=asyncio.create_task(server.serve())
            error_logger.setLevel(logging.ERROR)
            first_poll=time.monotonic()
            while not server.started or time.monotonic()-first_poll<5:
                if task.done():
                    await task;raise trial.Refused('empty_http_server_stopped')
                await asyncio.sleep(.25)
            protocol=config.http_protocol_class
            emit('progress','first_request_begin',request_ordinal=1,server_started=server.started,
                server_task_done=task.done(),http_protocol=protocol.__name__,
                keepalive_server_seconds=config.timeout_keep_alive,
                keepalive_client_seconds=httpx.Limits().keepalive_expiry,
                health_timeout_seconds=60,service_none=True,replayed_entries=0,
                audit_counts=dict(AUDIT),server_errors=dict(SERVER_ERRORS),loop_errors=dict(LOOP_ERRORS))
            stage='first_get_health';request_started=time.monotonic()
            # EXACT default persistent pool. There has been no previous request,
            # so no prior connection can be reused and there is no hidden retry.
            async with httpx.AsyncClient(trust_env=False,follow_redirects=False,timeout=60) as client:
                response=await client.get('http://127.0.0.1:8080/health')
                duration=time.monotonic()-request_started
                trial.need(response.status_code==200 and len(response.content)<=4096
                    and response.headers.get('cache-control')=='no-store'
                    and response.json().get('runtime',{}).get('sha256')==trial.RUNTIME_SHA,
                    'empty_health_response')
                success=True
                emit('progress','first_request_complete',request_ordinal=1,status=200,
                    request_seconds=duration,connection_reused=False,response_bytes=len(response.content),
                    audit_counts=dict(AUDIT),server_errors=dict(SERVER_ERRORS),loop_errors=dict(LOOP_ERRORS))
            stage='empty_server_shutdown';server.should_exit=True
            await asyncio.wait_for(task,25);task=None
            emit('result','complete',ok=True,request_ordinal=1,service_none=True,
                background_source_load=False,private_inputs_opened=False,provider_calls=0,
                retry_performed=False,connection_reused=False,runtime=identity_info,
                audit_counts=dict(AUDIT),server_errors=dict(SERVER_ERRORS),loop_errors=dict(LOOP_ERRORS),
                resources_before=before,resources_after=resources())
            return 0
    except BaseException as error:
        emit('result',stage,ok=False,request_ordinal=1,service_none=True,
            background_source_load=False,private_inputs_opened=False,replayed_entries=0,
            safe_exception_chain=safe_chain(error),server_started=None if server is None else server.started,
            server_task_done=None if task is None else task.done(),response_observed=success,
            audit_counts=dict(AUDIT),server_errors=dict(SERVER_ERRORS),loop_errors=dict(LOOP_ERRORS),
            resources_before=before,resources_after=resources())
        return 1
    finally:
        if server is not None:server.should_exit=True
        if task is not None and not task.done():
            done,_=await asyncio.wait({task},timeout=25)
            if not done:
                task.cancel();await asyncio.wait({task},timeout=2)
        error_logger.handlers=list(old_handlers);error_logger.setLevel(old_level)
        error_logger.propagate=old_propagate;loop.set_exception_handler(previous_handler)


def main():
    try:
        trial.need(not Path('/trial-input').exists(),'diagnostic_input_mount_forbidden')
        for name,expected in FROZEN.items():
            trial.need(hashlib.sha256((Path('/trial-code')/name).read_bytes()).hexdigest()==expected,
                       'diagnostic_frozen_code_mismatch')
        identity_info=trial.verify_runtime();trial.cgroup_snapshot()
        observe_audit();trial.guard_network()
        import uvloop
        result=uvloop.run(diagnose(identity_info))
    except BaseException as error:
        if not RESULT_SENT:
            emit('result','setup',ok=False,private_inputs_opened=False,
                safe_exception_chain=safe_chain(error),audit_counts=dict(AUDIT))
        result=1
    raise SystemExit(result)


if __name__=='__main__':
    main()
