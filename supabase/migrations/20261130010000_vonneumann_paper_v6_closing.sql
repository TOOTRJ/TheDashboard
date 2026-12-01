-- Forward18: one-way closing, exact first terminal preparation, and reserved
-- logical accounting. Base16/forward17 remain immutable. Do not install while
-- a bound runtime can log in or any old bound session remains; no termination
-- or credential mutation is performed here. Rollback closes the worker/login
-- and retains all evidence, never restores the unsafe old writer body.
-- Each new economic head atomically retains a bounded genuine prepared Stop.
-- Replacing that derived cache discards no accepted economic/source original;
-- each original row permanently retains the hash of its own admitted cache.
-- Legacy initialized heads without that proof remain readable, never resumed.
BEGIN;
SET LOCAL search_path=pg_catalog,pg_temp;
LOCK TABLE vn_paper_v6.bindings,vn_paper_v6.runs IN ACCESS EXCLUSIVE MODE;
CREATE TEMPORARY TABLE paper_v18_original(oid oid,acl aclitem[]) ON COMMIT DROP;
DO $guard$
DECLARE p pg_proc%ROWTYPE;
BEGIN
 SELECT * INTO STRICT p FROM pg_proc WHERE oid='vn_paper_v6.rpc(text,jsonb)'::regprocedure;
 IF encode(sha256(convert_to(p.prosrc,'UTF8')),'hex')<>'df41d6fb3180ed6e5318f67f2aab9cc167b410e550d00f547110a3f04fd93809'
  OR p.proowner<>'postgres'::regrole OR NOT p.prosecdef OR p.proconfig IS DISTINCT FROM ARRAY['search_path=pg_catalog, pg_temp']::text[] THEN
  RAISE EXCEPTION 'paper_closing_original_mismatch'; END IF;
 PERFORM pg_stat_clear_snapshot();
 IF EXISTS(SELECT 1 FROM vn_paper_v6.bindings b JOIN pg_roles r ON r.rolname=b.login WHERE r.rolcanlogin)
  OR EXISTS(SELECT 1 FROM pg_stat_activity a JOIN vn_paper_v6.bindings b ON a.usename=b.login WHERE a.pid<>pg_backend_pid()) THEN
  RAISE EXCEPTION 'paper_closing_old_writers_not_quiescent'; END IF;
 INSERT INTO pg_temp.paper_v18_original VALUES(p.oid,p.proacl);
END $guard$;
ALTER TABLE vn_paper_v6.runs
 ADD COLUMN protocol_version smallint NOT NULL DEFAULT 18 CHECK(protocol_version=18),
 ADD COLUMN closing_phase text NOT NULL DEFAULT 'open' CHECK(closing_phase IN ('open','closing','prepared','applied')),
 ADD COLUMN closing_request_id uuid,
 ADD COLUMN closing_reason text CHECK(closing_reason IN ('owner_stop','capacity','credential_deadline','history_gap','recovery','risk_halt')),
 ADD COLUMN frozen_revision bigint,
 ADD COLUMN frozen_head text,
 ADD COLUMN terminal_wire bytea CHECK(octet_length(terminal_wire) BETWEEN 1 AND 1400000),
 ADD COLUMN terminal_sha256 text CHECK(terminal_sha256 ~ '^[a-f0-9]{64}$'),
 ADD COLUMN rescue_wire bytea CHECK(octet_length(rescue_wire) BETWEEN 1 AND 524288),
 ADD COLUMN rescue_sha256 text CHECK(rescue_sha256 ~ '^[a-f0-9]{64}$'),
 ADD COLUMN rescue_for_sequence bigint,
 ADD COLUMN rescue_for_sha256 text,
 ADD CONSTRAINT paper_rescue_fields CHECK((rescue_wire IS NULL AND rescue_sha256 IS NULL AND rescue_for_sequence IS NULL AND rescue_for_sha256 IS NULL)
  OR (rescue_wire IS NOT NULL AND rescue_sha256 IS NOT NULL AND rescue_for_sequence IS NOT NULL AND rescue_for_sequence>0
   AND rescue_for_sha256 IS NOT NULL AND rescue_for_sha256 ~ '^[a-f0-9]{64}$')),
 ADD CONSTRAINT paper_closing_fields CHECK(
  (closing_phase='open' AND closing_request_id IS NULL AND closing_reason IS NULL AND frozen_revision IS NULL AND frozen_head IS NULL AND terminal_wire IS NULL AND terminal_sha256 IS NULL)
  OR (closing_phase<>'open' AND closing_request_id IS NOT NULL AND closing_reason IS NOT NULL AND frozen_revision IS NOT NULL AND frozen_revision>=0
    AND ((frozen_revision=0 AND frozen_head IS NULL) OR (frozen_revision>0 AND frozen_head IS NOT NULL AND frozen_head ~ '^[a-f0-9]{64}$'))
    AND ((closing_phase='closing' AND terminal_wire IS NULL AND terminal_sha256 IS NULL)
      OR (closing_phase IN ('prepared','applied') AND terminal_wire IS NOT NULL AND terminal_sha256 IS NOT NULL))));
ALTER TABLE vn_paper_v6.entries ADD COLUMN rescue_sha256 text CHECK(rescue_sha256 ~ '^[a-f0-9]{64}$');
ALTER TABLE vn_paper_v6.rejections ADD COLUMN rescue_sha256 text CHECK(rescue_sha256 ~ '^[a-f0-9]{64}$');
ALTER TABLE vn_paper_v6.runs ALTER COLUMN bytes SET DEFAULT 512;
-- Complete logical payload+metadata accounting, independent of compression,
-- TOAST, indexes or physical billing. Every extant row is included exactly once.
UPDATE vn_paper_v6.runs r SET bytes=512
 +coalesce((SELECT sum(octet_length(wire)+512) FROM vn_paper_v6.entries x WHERE (x.owner_id,x.run_id)=(r.owner_id,r.run_id)),0)
 +coalesce((SELECT sum(octet_length(wire)+512) FROM vn_paper_v6.rejections x WHERE (x.owner_id,x.run_id)=(r.owner_id,r.run_id)),0)
 +coalesce((SELECT sum(octet_length(wire)+512) FROM vn_paper_v6.artifacts x WHERE (x.owner_id,x.run_id)=(r.owner_id,r.run_id)),0)
 +coalesce((SELECT sum(octet_length(wire)+512) FROM vn_paper_v6.sources x WHERE (x.owner_id,x.run_id)=(r.owner_id,r.run_id)),0)
 +512*(SELECT count(*) FROM vn_paper_v6.controls x WHERE (x.owner_id,x.run_id)=(r.owner_id,r.run_id));
DO $accounting$
BEGIN
 IF EXISTS(SELECT 1 FROM (SELECT owner_id,run_id FROM vn_paper_v6.entries UNION ALL SELECT owner_id,run_id FROM vn_paper_v6.rejections
   UNION ALL SELECT owner_id,run_id FROM vn_paper_v6.artifacts UNION ALL SELECT owner_id,run_id FROM vn_paper_v6.sources
   UNION ALL SELECT owner_id,run_id FROM vn_paper_v6.controls) x
   WHERE NOT EXISTS(SELECT 1 FROM vn_paper_v6.runs r WHERE (r.owner_id,r.run_id)=(x.owner_id,x.run_id))) THEN RAISE EXCEPTION 'paper_closing_orphan_evidence_refused'; END IF;
 IF EXISTS(SELECT 1 FROM vn_paper_v6.runs WHERE bytes>1070596096) THEN RAISE EXCEPTION 'paper_closing_existing_capacity_refused'; END IF;
END $accounting$;
CREATE OR REPLACE FUNCTION vn_paper_v6.rpc(operation text,body jsonb) RETURNS jsonb
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $f$
DECLARE
 b vn_paper_v6.bindings%ROWTYPE; r vn_paper_v6.runs%ROWTYPE;
 e vn_paper_v6.entries%ROWTYPE; a vn_paper_v6.artifacts%ROWTYPE; j vn_paper_v6.rejections%ROWTYPE;
 s vn_paper_v6.sources%ROWTYPE; c vn_paper_v6.controls%ROWTYPE;
 raw bytea; document jsonb; digest text; key_id uuid; n integer; after_seq bigint;
 result jsonb; stamp timestamptz;
 close_reason text; close_id uuid; write_cost bigint; reply jsonb; bundle jsonb; item jsonb; frozen_positions jsonb;
 rescue_raw bytea; rescue_digest text; rescue_document jsonb; rescue_id uuid; rescue_ready boolean;
 prior text; seq bigint; terminal_id uuid; slot text; id_bytes bytea; entry_count integer; total_cost bigint; close_control_cost bigint;
BEGIN
 SELECT * INTO STRICT b FROM vn_paper_v6.bindings WHERE login=session_user::name AND expires_at>clock_timestamp();
 IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname=session_user AND (rolsuper OR rolcreatedb OR rolcreaterole OR rolinherit OR rolreplication OR rolbypassrls OR NOT rolcanlogin OR rolvaliduntil<=clock_timestamp())) THEN
  RAISE EXCEPTION 'paper_principal_refused' USING ERRCODE='42501';
 END IF;
 IF jsonb_typeof(body)<>'object' OR body->>'owner_id' IS DISTINCT FROM b.owner_id::text OR body->>'run_id' IS DISTINCT FROM b.run_id::text THEN
  RAISE EXCEPTION 'paper_scope_refused' USING ERRCODE='42501';
 END IF;
 -- Serialize both source quota and transition/control ordering for this run.
 INSERT INTO vn_paper_v6.runs(owner_id,run_id) VALUES(b.owner_id,b.run_id) ON CONFLICT DO NOTHING;
 SELECT * INTO STRICT r FROM vn_paper_v6.runs WHERE owner_id=b.owner_id AND run_id=b.run_id FOR UPDATE;
 -- A queued operation cannot retain an authorization that expired or changed
 -- while it waited. Preserve the original scope instead of switching bindings.
 -- This is a post-lock check, not a deferred COMMIT deadline; the caller also
 -- owns an eight-second transaction timeout.
 IF NOT EXISTS(SELECT 1 FROM vn_paper_v6.bindings WHERE login=session_user::name
    AND owner_id=b.owner_id AND run_id=b.run_id AND expires_at>clock_timestamp())
    OR EXISTS(SELECT 1 FROM pg_roles WHERE rolname=session_user AND
       (rolsuper OR rolcreatedb OR rolcreaterole OR rolinherit OR rolreplication OR rolbypassrls OR NOT rolcanlogin OR rolvaliduntil<=clock_timestamp())) THEN
  RAISE EXCEPTION 'paper_principal_refused' USING ERRCODE='42501';
 END IF;
 -- Refresh a successfully renewed deadline after the run lock, retaining the
 -- exact pre-lock identity. Closing/shortened bindings were already refused.
 SELECT * INTO STRICT b FROM vn_paper_v6.bindings WHERE login=session_user::name
  AND owner_id=b.owner_id AND run_id=b.run_id AND expires_at>clock_timestamp();

 -- This descriptor is bound to the installed function body and durable run
 -- protocol, not a caller-supplied version or an unauthenticated negative lookup.
 rescue_ready=r.revision>0 AND r.rescue_wire IS NOT NULL AND r.rescue_for_sequence=r.revision AND r.rescue_for_sha256=r.head
  AND encode(sha256(r.rescue_wire),'hex')=r.rescue_sha256;
 reply=jsonb_build_object('owner_id',b.owner_id,'run_id',b.run_id,'protocol',r.protocol_version,
  'rpc_body_sha256',(SELECT encode(sha256(convert_to(p.prosrc,'UTF8')),'hex') FROM pg_proc p WHERE p.oid='vn_paper_v6.rpc(text,jsonb)'::regprocedure),
  'phase',r.closing_phase,'request_id',r.closing_request_id,'reason',r.closing_reason,'closing_reason',r.closing_reason,
  'frozen_sequence',r.frozen_revision,'frozen_sha256',r.frozen_head,
  'bundle_wire',CASE WHEN r.terminal_wire IS NULL THEN NULL ELSE encode(r.terminal_wire,'base64') END,
  'bundle_sha256',r.terminal_sha256,'bytes',r.bytes,'accounted_bytes',r.bytes,
  'normal_limit',1070596096,'reserve_bytes',3145728,'rescue_ready',rescue_ready,
  'rescue_sha256',r.rescue_sha256,'rescue_for_sequence',r.rescue_for_sequence,'rescue_for_sha256',r.rescue_for_sha256,
  'expires_at_us',(SELECT floor(extract(epoch FROM least(b.expires_at,p.rolvaliduntil))*1000000)::bigint FROM pg_roles p WHERE p.rolname=session_user),
  'db_now_us',ceil(extract(epoch FROM clock_timestamp())*1000000)::bigint);
 IF operation='head' THEN RETURN reply||jsonb_build_object('sequence',r.revision,'sha256',r.head); END IF;
 IF operation='get_closing' THEN RETURN CASE WHEN r.closing_phase='open' THEN 'null'::jsonb ELSE reply END; END IF;
 IF operation='get_rescue' THEN
  IF NOT rescue_ready THEN RETURN 'null'::jsonb; END IF;
  RETURN reply||jsonb_build_object('head_sequence',r.revision,'head_sha256',r.head,'wire',encode(r.rescue_wire,'base64'),'sha256',r.rescue_sha256);
 END IF;

 -- Existing originals always win before admission/fence/capacity checks. A
 -- read-only resolve may prove permanent exclusion only for ordinary UUIDv4
 -- entries; deterministic UUIDv8 terminal identities are a disjoint namespace.
 IF operation IN ('append','resolve') THEN
  key_id=(body->>'command_id')::uuid;raw=decode(body->>'wire','base64');
  rescue_digest=body->>'rescue_sha256';
  IF rescue_digest IS NOT NULL OR body->>'rescue_wire' IS NOT NULL THEN
   rescue_raw=decode(body->>'rescue_wire','base64');
   IF octet_length(rescue_raw) NOT BETWEEN 1 AND 524288 OR rescue_raw IS NULL OR rescue_digest IS NULL OR encode(sha256(rescue_raw),'hex') IS DISTINCT FROM rescue_digest THEN RAISE EXCEPTION 'paper_rescue_original_refused'; END IF;
  END IF;
  SELECT * INTO e FROM vn_paper_v6.entries WHERE owner_id=b.owner_id AND run_id=b.run_id AND command_id=key_id;
  IF FOUND THEN IF e.wire IS DISTINCT FROM raw OR e.rescue_sha256 IS DISTINCT FROM rescue_digest THEN RAISE EXCEPTION 'paper_original_conflict'; END IF; RETURN jsonb_build_object('wire',encode(e.wire,'base64'),'rescue_sha256',e.rescue_sha256); END IF;
  SELECT * INTO j FROM vn_paper_v6.rejections WHERE owner_id=b.owner_id AND run_id=b.run_id AND command_id=key_id;
  IF FOUND THEN IF j.wire IS DISTINCT FROM raw OR j.rescue_sha256 IS DISTINCT FROM rescue_digest THEN RAISE EXCEPTION 'paper_original_conflict'; END IF; RETURN jsonb_build_object('refused',true,'reason','stop_committed','wire',encode(j.wire,'base64'),'stop_request_id',j.stop_request_id,'rescue_sha256',j.rescue_sha256); END IF;
   IF octet_length(raw) NOT BETWEEN 1 AND 524288 THEN RAISE EXCEPTION 'paper_entry_bound'; END IF;
   document=convert_from(raw,'UTF8')::jsonb;
   -- Validate the original against its own expected predecessor before checking
   -- Stop. A late original may be valid but stale against the now-stopped head;
   -- its durable refusal must remain independently reconcilable by original ID.
   IF jsonb_typeof(document) IS DISTINCT FROM 'object'
      OR document->>'format' IS DISTINCT FROM 'dashboard-prospective-paper-journal-v1'
      OR document->>'owner_id' IS DISTINCT FROM b.owner_id::text OR document->>'run_id' IS DISTINCT FROM b.run_id::text
      OR document->>'command_id' IS DISTINCT FROM key_id::text
      OR body->>'expected_sequence' IS NULL OR (body->>'expected_sequence')::bigint<0
      OR ((body->>'expected_sequence')::bigint=0 AND body->>'expected_sha256' IS NOT NULL)
      OR ((body->>'expected_sequence')::bigint>0 AND coalesce(body->>'expected_sha256' !~ '^[a-f0-9]{64}$',true))
      OR (document->>'sequence')::bigint IS DISTINCT FROM (body->>'expected_sequence')::bigint+1
      OR document->>'previous_sha256' IS DISTINCT FROM body->>'expected_sha256'
      OR jsonb_typeof(document->'candidate_wire') IS DISTINCT FROM 'string'
      OR coalesce(document->>'candidate_sha256' !~ '^[a-f0-9]{64}$',true)
      OR encode(sha256(convert_to(document->>'candidate_wire','UTF8')),'hex') IS DISTINCT FROM document->>'candidate_sha256' THEN
    RAISE EXCEPTION 'paper_entry_refused';
   END IF;

  IF operation='resolve' THEN
   IF r.closing_phase<>'open' AND substring(key_id::text FROM 15 FOR 1)='4' THEN
    RETURN reply||jsonb_build_object('refused',true,'reason','closing_committed','wire',encode(raw,'base64'));
   END IF;
   RETURN 'null'::jsonb;
  END IF;
  IF substring(key_id::text FROM 15 FOR 1)<>'4' OR substring(key_id::text FROM 20 FOR 1) NOT IN ('8','9','a','b') THEN RAISE EXCEPTION 'paper_ordinary_identity_refused'; END IF;
  IF rescue_raw IS NULL THEN RAISE EXCEPTION 'paper_rescue_original_required'; END IF;
  rescue_document=convert_from(rescue_raw,'UTF8')::jsonb;
  digest=encode(sha256(raw),'hex');
  id_bytes=substring(sha256(convert_to('dashboard-paper-rescue-v1/'||b.owner_id::text||'/'||b.run_id::text||'/'||digest||'/stop','UTF8')) FROM 1 FOR 16);
  id_bytes=set_byte(set_byte(id_bytes,6,(get_byte(id_bytes,6)&15)|128),8,(get_byte(id_bytes,8)&63)|128);
  rescue_id=encode(id_bytes,'hex')::uuid;
  IF rescue_document->>'format' IS DISTINCT FROM 'dashboard-prospective-paper-journal-v1'
   OR rescue_document->>'owner_id' IS DISTINCT FROM b.owner_id::text OR rescue_document->>'run_id' IS DISTINCT FROM b.run_id::text
   OR rescue_document->>'command_id' IS DISTINCT FROM rescue_id::text OR (rescue_document->>'sequence')::bigint IS DISTINCT FROM (document->>'sequence')::bigint+1
   OR rescue_document->>'previous_sha256' IS DISTINCT FROM digest OR jsonb_typeof(rescue_document->'candidate_wire') IS DISTINCT FROM 'string'
   OR encode(sha256(convert_to(rescue_document->>'candidate_wire','UTF8')),'hex') IS DISTINCT FROM rescue_document->>'candidate_sha256'
   OR rescue_document->'witness'->>'kind' IS DISTINCT FROM 'control' OR rescue_document->'witness'->>'action' IS DISTINCT FROM 'stop'
   OR (rescue_document->>'candidate_wire')::jsonb->'transition'->'after'->>'status' IS DISTINCT FROM 'stopped'
   OR jsonb_typeof((document->>'candidate_wire')::jsonb->'transition'->'after'->'positions') IS DISTINCT FROM 'array'
   OR (rescue_document->>'candidate_wire')::jsonb->'transition'->'after'->'positions' IS DISTINCT FROM (document->>'candidate_wire')::jsonb->'transition'->'after'->'positions'
   OR (rescue_document->>'candidate_wire')::jsonb->'transition'->'after'->'accounts' IS DISTINCT FROM (document->>'candidate_wire')::jsonb->'transition'->'after'->'accounts'
   OR (rescue_document->>'candidate_wire')::jsonb->'transition'->'after'->'reserve' IS DISTINCT FROM (document->>'candidate_wire')::jsonb->'transition'->'after'->'reserve' THEN RAISE EXCEPTION 'paper_rescue_original_refused'; END IF;
  write_cost=octet_length(raw)+512+octet_length(rescue_raw)+512-coalesce(octet_length(r.rescue_wire)+512,0);
 ELSIF operation='put_artifact'  THEN
  raw=decode(body->>'wire','base64');digest=body->>'sha256';
  SELECT * INTO a FROM vn_paper_v6.artifacts WHERE owner_id=b.owner_id AND run_id=b.run_id AND kind=body->>'kind' AND sha256=digest;
  IF FOUND THEN IF a.wire IS DISTINCT FROM raw THEN RAISE EXCEPTION 'paper_original_conflict'; END IF; RETURN jsonb_build_object('wire',encode(a.wire,'base64')); END IF;
  document=convert_from(raw,'UTF8')::jsonb;
  IF octet_length(raw) NOT BETWEEN 1 AND 8388608 OR body->>'kind' NOT IN ('mark','history','series') OR digest IS NULL OR digest !~ '^[a-f0-9]{64}$'
   OR document->>'format' IS DISTINCT FROM 'dashboard-prospective-source-recipe-v1' OR document->>'kind' IS DISTINCT FROM body->>'kind' OR document->>'sha256' IS DISTINCT FROM digest THEN RAISE EXCEPTION 'paper_artifact_refused'; END IF;
  write_cost=octet_length(raw)+512;
 ELSIF operation IN ('admit_source','seal_sources') THEN
  key_id=(body->>'packet_id')::uuid;raw=decode(body->>'wire','base64');
  SELECT * INTO s FROM vn_paper_v6.sources WHERE owner_id=b.owner_id AND run_id=b.run_id AND packet_id=key_id;
  IF FOUND THEN IF s.wire IS DISTINCT FROM raw THEN RAISE EXCEPTION 'paper_original_conflict'; END IF; RETURN jsonb_build_object('packet_id',s.packet_id,'sequence',s.sequence,'sha256',s.sha256,'wire',encode(s.wire,'base64'),'accepted_at_us',(extract(epoch FROM s.accepted_at)*1000000)::bigint,'sealed_at_us',(extract(epoch FROM s.accepted_at)*1000000)::bigint,'available_at_upper_us',ceil(extract(epoch FROM clock_timestamp())*1000000)::bigint,'receipt_sha256',s.receipt_sha256); END IF;
  IF octet_length(raw) NOT BETWEEN 1 AND 1048576 THEN RAISE EXCEPTION 'paper_source_bound'; END IF;
  write_cost=octet_length(raw)+512;
 ELSIF operation='control' THEN
  key_id=(body->>'request_id')::uuid;
  SELECT * INTO c FROM vn_paper_v6.controls WHERE owner_id=b.owner_id AND run_id=b.run_id AND request_id=key_id;
  IF FOUND THEN IF c.action IS DISTINCT FROM body->>'action' THEN RAISE EXCEPTION 'paper_original_conflict'; END IF; RETURN to_jsonb(c); END IF;
  IF body->>'action' IS NULL OR body->>'action' NOT IN ('start','stop') THEN RAISE EXCEPTION 'paper_control_refused'; END IF;
  write_cost=512;
 END IF;
 IF write_cost IS NOT NULL OR operation IN ('begin_close','prepare_terminal','apply_terminal') THEN
  IF jsonb_typeof(body->'protocol') IS DISTINCT FROM 'number' OR body->>'protocol' IS DISTINCT FROM '18' THEN RAISE EXCEPTION 'paper_protocol_refused'; END IF;
 END IF;

 IF operation='begin_close' THEN
  close_id=(body->>'request_id')::uuid;close_reason=body->>'reason';
  IF close_id IS NULL OR close_reason IS NULL OR close_reason NOT IN ('owner_stop','capacity','credential_deadline','history_gap','recovery','risk_halt') THEN RAISE EXCEPTION 'paper_closing_reason_refused'; END IF;
 ELSIF operation='control' AND body->>'action'='stop' AND r.revision>0 THEN
  close_id=key_id;close_reason='owner_stop';
 ELSIF write_cost IS NOT NULL AND r.closing_phase='open' THEN
  IF r.revision>0 AND NOT rescue_ready THEN close_reason='recovery';
  ELSIF r.bytes+write_cost>1070596096 THEN close_reason='capacity';
  ELSIF clock_timestamp()>=(SELECT least(b.expires_at,p.rolvaliduntil)-interval '120 seconds' FROM pg_roles p WHERE p.rolname=session_user) THEN close_reason='credential_deadline'; END IF;
  IF close_reason IS NOT NULL THEN close_id=CASE WHEN operation='control' AND body->>'action'='stop' THEN key_id ELSE gen_random_uuid() END; END IF;
 END IF;
 IF r.closing_phase='open' AND close_id IS NOT NULL THEN
  SELECT * INTO c FROM vn_paper_v6.controls WHERE owner_id=b.owner_id AND run_id=b.run_id AND request_id=close_id;
  IF FOUND THEN
   IF c.action<>'stop' OR c.sequence<>(SELECT max(sequence) FROM vn_paper_v6.controls WHERE owner_id=b.owner_id AND run_id=b.run_id) THEN RAISE EXCEPTION 'paper_original_conflict'; END IF;
   close_control_cost=0;
  ELSE
   INSERT INTO vn_paper_v6.controls(owner_id,run_id,request_id,action) VALUES(b.owner_id,b.run_id,close_id,'stop') RETURNING * INTO STRICT c;
   close_control_cost=512;
  END IF;
  UPDATE vn_paper_v6.runs SET closing_phase='closing',closing_request_id=close_id,closing_reason=close_reason,
   frozen_revision=revision,frozen_head=head,bytes=bytes+close_control_cost+1024 WHERE owner_id=b.owner_id AND run_id=b.run_id RETURNING * INTO STRICT r;
  reply=reply||jsonb_build_object('phase',r.closing_phase,'request_id',r.closing_request_id,'reason',r.closing_reason,'closing_reason',r.closing_reason,
   'frozen_sequence',r.frozen_revision,'frozen_sha256',r.frozen_head,'bytes',r.bytes,'accounted_bytes',r.bytes);
 END IF;
 IF operation='begin_close' THEN RETURN reply; END IF;
 IF r.closing_phase<>'open' AND write_cost IS NOT NULL THEN
  IF operation='control' AND body->>'action'='stop' THEN
   SELECT * INTO STRICT c FROM vn_paper_v6.controls WHERE owner_id=b.owner_id AND run_id=b.run_id AND request_id=r.closing_request_id;
   RETURN to_jsonb(c);
  ELSIF operation='append' THEN
   RETURN reply||jsonb_build_object('refused',true,'reason','closing_committed','wire',encode(raw,'base64'));
  END IF;
  RETURN reply||jsonb_build_object('closed',true);
 END IF;

 IF operation='prepare_terminal' THEN
  IF r.closing_phase='open' OR (body->>'request_id')::uuid IS DISTINCT FROM r.closing_request_id THEN RAISE EXCEPTION 'paper_closing_original_refused'; END IF;
  IF r.terminal_wire IS NOT NULL THEN RETURN reply; END IF;
  raw=decode(body->>'wire','base64');digest=body->>'sha256';
  IF octet_length(raw) NOT BETWEEN 1 AND 1400000 OR encode(sha256(raw),'hex') IS DISTINCT FROM digest THEN RAISE EXCEPTION 'paper_terminal_bundle_refused'; END IF;
  bundle=convert_from(raw,'UTF8')::jsonb;
  IF jsonb_typeof(bundle) IS DISTINCT FROM 'object' OR (SELECT array_agg(key ORDER BY key) FROM jsonb_object_keys(bundle) AS fields(key)) IS DISTINCT FROM ARRAY['closing_request_id','entries','format','frozen_sequence','frozen_sha256','owner_id','run_id']::text[]
   OR bundle->>'format' IS DISTINCT FROM 'dashboard-paper-terminal-bundle-v1'
   OR bundle->>'owner_id' IS DISTINCT FROM b.owner_id::text OR bundle->>'run_id' IS DISTINCT FROM b.run_id::text
   OR bundle->>'closing_request_id' IS DISTINCT FROM r.closing_request_id::text
   OR jsonb_typeof(bundle->'frozen_sequence') IS DISTINCT FROM 'number' OR bundle->>'frozen_sequence' !~ '^(0|[1-9][0-9]*)$'
   OR (bundle->>'frozen_sequence')::bigint IS DISTINCT FROM r.frozen_revision OR bundle->>'frozen_sha256' IS DISTINCT FROM r.frozen_head
   OR jsonb_typeof(bundle->'entries') IS DISTINCT FROM 'array' THEN RAISE EXCEPTION 'paper_terminal_bundle_refused'; END IF;
  entry_count=jsonb_array_length(bundle->'entries');
  IF (r.frozen_revision=0 AND entry_count<>0) OR (r.frozen_revision>0 AND entry_count<>1) THEN RAISE EXCEPTION 'paper_terminal_bundle_refused'; END IF;
  IF r.frozen_revision>0 THEN
   IF NOT rescue_ready OR r.rescue_for_sequence IS DISTINCT FROM r.frozen_revision OR r.rescue_for_sha256 IS DISTINCT FROM r.frozen_head
    OR encode(sha256(r.rescue_wire),'hex') IS DISTINCT FROM r.rescue_sha256
    OR jsonb_typeof(bundle->'entries'->0) IS DISTINCT FROM 'string'
    OR decode(bundle->'entries'->>0,'base64') IS DISTINCT FROM r.rescue_wire THEN RAISE EXCEPTION 'paper_terminal_cached_original_refused'; END IF;
  END IF;
  raw=decode(body->>'wire','base64');
  UPDATE vn_paper_v6.runs SET terminal_wire=raw,terminal_sha256=digest,closing_phase='prepared',bytes=bytes+octet_length(raw)+512
   WHERE owner_id=b.owner_id AND run_id=b.run_id RETURNING * INTO STRICT r;
  RETURN reply||jsonb_build_object('phase','prepared','bundle_wire',encode(r.terminal_wire,'base64'),'bundle_sha256',r.terminal_sha256,'bytes',r.bytes,'accounted_bytes',r.bytes);
 ELSIF operation='apply_terminal' THEN
  IF r.closing_phase NOT IN ('prepared','applied') OR (body->>'request_id')::uuid IS DISTINCT FROM r.closing_request_id
   OR body->>'sha256' IS DISTINCT FROM r.terminal_sha256 THEN RAISE EXCEPTION 'paper_terminal_original_refused'; END IF;
  IF r.closing_phase='applied' THEN RETURN reply; END IF;
  IF r.revision IS DISTINCT FROM r.frozen_revision OR r.head IS DISTINCT FROM r.frozen_head THEN RAISE EXCEPTION 'paper_terminal_head_changed'; END IF;
  bundle=convert_from(r.terminal_wire,'UTF8')::jsonb;seq=r.revision;prior=r.head;total_cost=0;
  FOR item IN SELECT value FROM jsonb_array_elements(bundle->'entries') LOOP
   raw=decode(item#>>'{}','base64');document=convert_from(raw,'UTF8')::jsonb;seq=seq+1;prior=encode(sha256(raw),'hex');
   INSERT INTO vn_paper_v6.entries(owner_id,run_id,command_id,sequence,sha256,wire)
    VALUES(b.owner_id,b.run_id,(document->>'command_id')::uuid,seq,prior,raw) RETURNING * INTO STRICT e;
   IF (e.owner_id,e.run_id,e.command_id,e.sequence,e.sha256,e.wire) IS DISTINCT FROM
    (b.owner_id,b.run_id,(document->>'command_id')::uuid,seq,prior,raw) THEN
    RAISE EXCEPTION 'paper_terminal_retained_original_refused'; END IF;
   total_cost=total_cost+octet_length(raw)+512;
  END LOOP;
  UPDATE vn_paper_v6.runs SET closing_phase='applied',revision=seq,head=prior,bytes=bytes+total_cost
   WHERE owner_id=b.owner_id AND run_id=b.run_id RETURNING * INTO STRICT r;
  RETURN reply||jsonb_build_object('phase','applied','sequence',r.revision,'sha256',r.head,'bytes',r.bytes,'accounted_bytes',r.bytes);
 END IF;
 IF operation='append' THEN
  SELECT * INTO c FROM vn_paper_v6.controls WHERE owner_id=b.owner_id AND run_id=b.run_id ORDER BY sequence DESC LIMIT 1;
  IF c.action IS DISTINCT FROM 'start' THEN
   IF c.action IS DISTINCT FROM 'stop' THEN RAISE EXCEPTION 'paper_control_closed'; END IF;
   INSERT INTO vn_paper_v6.rejections(owner_id,run_id,command_id,wire,stop_request_id,rescue_sha256)
    VALUES(b.owner_id,b.run_id,key_id,raw,c.request_id,rescue_digest) RETURNING * INTO STRICT j;
   UPDATE vn_paper_v6.runs SET bytes=bytes+octet_length(raw)+512 WHERE owner_id=b.owner_id AND run_id=b.run_id RETURNING * INTO STRICT r;
   RETURN jsonb_build_object('refused',true,'reason','stop_committed','wire',encode(j.wire,'base64'),'stop_request_id',j.stop_request_id,'rescue_sha256',j.rescue_sha256);
  END IF;
  IF (body->>'expected_sequence')::bigint IS DISTINCT FROM r.revision OR body->>'expected_sha256' IS DISTINCT FROM r.head THEN RAISE EXCEPTION 'paper_revision_conflict'; END IF;
  INSERT INTO vn_paper_v6.entries(owner_id,run_id,command_id,sequence,sha256,wire,rescue_sha256)
   VALUES(b.owner_id,b.run_id,key_id,r.revision+1,encode(sha256(raw),'hex'),raw,rescue_digest) RETURNING * INTO STRICT e;
  UPDATE vn_paper_v6.runs SET revision=e.sequence,head=e.sha256,bytes=bytes+write_cost,
   rescue_wire=rescue_raw,rescue_sha256=rescue_digest,rescue_for_sequence=e.sequence,rescue_for_sha256=e.sha256
   WHERE owner_id=b.owner_id AND run_id=b.run_id RETURNING * INTO STRICT r;
  RETURN jsonb_build_object('wire',encode(e.wire,'base64'),'rescue_sha256',e.rescue_sha256);
 ELSIF operation='get' THEN
  SELECT * INTO e FROM vn_paper_v6.entries WHERE owner_id=b.owner_id AND run_id=b.run_id AND command_id=(body->>'command_id')::uuid;
  IF FOUND THEN RETURN jsonb_build_object('wire',encode(e.wire,'base64'),'rescue_sha256',e.rescue_sha256); END IF;
  SELECT * INTO j FROM vn_paper_v6.rejections WHERE owner_id=b.owner_id AND run_id=b.run_id AND command_id=(body->>'command_id')::uuid;
  RETURN CASE WHEN FOUND THEN jsonb_build_object('refused',true,'reason','stop_committed','wire',encode(j.wire,'base64'),'stop_request_id',j.stop_request_id,'rescue_sha256',j.rescue_sha256) ELSE 'null'::jsonb END;
 ELSIF operation='scan' THEN
  n=(body->>'limit')::integer; after_seq=(body->>'after_sequence')::bigint;
  IF n IS NULL OR after_seq IS NULL OR n NOT BETWEEN 1 AND 25 OR after_seq<0 THEN RAISE EXCEPTION 'paper_page_bound'; END IF;
  SELECT coalesce(jsonb_agg(jsonb_build_object('wire',encode(t.wire,'base64')) ORDER BY t.sequence),'[]'::jsonb) INTO result FROM
   (SELECT * FROM vn_paper_v6.entries WHERE owner_id=b.owner_id AND run_id=b.run_id AND sequence>after_seq ORDER BY sequence LIMIT n) t;
  RETURN result;
 ELSIF operation='put_artifact' THEN
  raw=decode(body->>'wire','base64'); digest=body->>'sha256'; document=convert_from(raw,'UTF8')::jsonb;
  IF document->>'format' IS DISTINCT FROM 'dashboard-prospective-source-recipe-v1' OR document->>'kind' IS DISTINCT FROM body->>'kind'
   OR document->>'sha256' IS DISTINCT FROM digest THEN RAISE EXCEPTION 'paper_artifact_refused'; END IF;
  SELECT * INTO a FROM vn_paper_v6.artifacts WHERE owner_id=b.owner_id AND run_id=b.run_id AND kind=body->>'kind' AND sha256=digest;
  IF FOUND THEN IF a.wire IS DISTINCT FROM raw THEN RAISE EXCEPTION 'paper_original_conflict'; END IF;
  ELSE
   INSERT INTO vn_paper_v6.artifacts(owner_id,run_id,kind,sha256,wire) VALUES(b.owner_id,b.run_id,body->>'kind',digest,raw) RETURNING * INTO STRICT a;
   UPDATE vn_paper_v6.runs SET bytes=bytes+octet_length(raw)+512 WHERE owner_id=b.owner_id AND run_id=b.run_id RETURNING * INTO STRICT r;
  END IF;
  RETURN jsonb_build_object('wire',encode(a.wire,'base64'));
 ELSIF operation='get_artifact' THEN
  SELECT * INTO a FROM vn_paper_v6.artifacts WHERE owner_id=b.owner_id AND run_id=b.run_id AND kind=body->>'kind' AND sha256=body->>'sha256';
  RETURN CASE WHEN FOUND THEN jsonb_build_object('wire',encode(a.wire,'base64')) ELSE 'null'::jsonb END;
 ELSIF operation='artifact_inventory' THEN
  n=(body->>'limit')::integer; after_seq=(body->>'after_sequence')::bigint;
  IF n IS NULL OR after_seq IS NULL OR n NOT BETWEEN 1 AND 25 OR after_seq<0 THEN RAISE EXCEPTION 'paper_page_bound'; END IF;
  -- Bound both row count and cumulative retained bytes before JSON/base64.
  -- One8MiBrecipe still fits alone; many small mark recipes share a page.
  SELECT coalesce(jsonb_agg(jsonb_build_object('sequence',t.sequence,'kind',t.kind,'sha256',t.sha256,'wire',encode(t.wire,'base64')) ORDER BY t.sequence),'[]'::jsonb) INTO result FROM
   (SELECT q.*,sum(octet_length(q.wire)) OVER(ORDER BY q.sequence) AS page_bytes FROM
    (SELECT * FROM vn_paper_v6.artifacts WHERE owner_id=b.owner_id AND run_id=b.run_id AND sequence>after_seq ORDER BY sequence LIMIT n) q) t
   WHERE t.page_bytes<=8388608;
  RETURN result;
 ELSIF operation IN ('admit_source','get_source','seal_sources') THEN
  key_id=(body->>'packet_id')::uuid;
  SELECT * INTO s FROM vn_paper_v6.sources WHERE owner_id=b.owner_id AND run_id=b.run_id AND packet_id=key_id;
  IF operation IN ('admit_source','seal_sources') THEN
   raw=decode(body->>'wire','base64');
   IF FOUND THEN IF s.wire IS DISTINCT FROM raw THEN RAISE EXCEPTION 'paper_original_conflict'; END IF;
   ELSE
    IF operation='seal_sources' THEN
     document=convert_from(raw,'UTF8')::jsonb;
     IF document->>'kind' IS DISTINCT FROM 'seal'
      OR document->>'start_second' IS NULL OR document->>'end_second' IS NULL
      OR document->>'through_ingest_sequence' IS NULL OR document->>'records_sha256' IS NULL
      OR (document->>'start_second')::bigint<0 OR (document->>'through_ingest_sequence')::bigint<1
      OR (document->>'start_second')::bigint % 900 <> 0 OR (document->>'end_second')::bigint % 900 <> 0
      OR (document->>'end_second')::bigint-(document->>'start_second')::bigint NOT IN (54900,1800)
      OR (document->>'end_second')::bigint*1000000+5000000>extract(epoch FROM clock_timestamp())*1000000
      OR document->>'records_sha256' !~ '^[a-f0-9]{64}$'
      OR (document->>'through_ingest_sequence')::bigint>coalesce((SELECT max(sequence) FROM vn_paper_v6.sources WHERE owner_id=b.owner_id AND run_id=b.run_id),0) THEN
      RAISE EXCEPTION 'paper_seal_refused';
     END IF;
    END IF;
    stamp=clock_timestamp();digest=encode(sha256(raw),'hex');
    INSERT INTO vn_paper_v6.sources(owner_id,run_id,packet_id,sha256,wire,accepted_at,receipt_sha256)
     VALUES(b.owner_id,b.run_id,key_id,digest,raw,stamp,encode(sha256(convert_to(b.owner_id::text||'/'||b.run_id::text||'/'||key_id::text||'/'||digest||'/'||stamp::text,'UTF8')),'hex')) RETURNING * INTO STRICT s;
    UPDATE vn_paper_v6.runs SET bytes=bytes+octet_length(raw)+512 WHERE owner_id=b.owner_id AND run_id=b.run_id RETURNING * INTO STRICT r;
   END IF;
  END IF;
  IF s.packet_id IS NULL THEN RETURN 'null'::jsonb; END IF;
  RETURN jsonb_build_object('packet_id',s.packet_id,'sequence',s.sequence,'sha256',s.sha256,'wire',encode(s.wire,'base64'),
   'accepted_at_us',(extract(epoch FROM s.accepted_at)*1000000)::bigint,'sealed_at_us',(extract(epoch FROM s.accepted_at)*1000000)::bigint,'available_at_upper_us',ceil(extract(epoch FROM clock_timestamp())*1000000)::bigint,'receipt_sha256',s.receipt_sha256);
 ELSIF operation='source_inventory' THEN
  n=(body->>'limit')::integer;after_seq=(body->>'after_sequence')::bigint;
  IF n IS NULL OR after_seq IS NULL OR n NOT BETWEEN 1 AND 25 OR after_seq<0 THEN RAISE EXCEPTION 'paper_page_bound'; END IF;
  SELECT coalesce(jsonb_agg(jsonb_build_object('packet_id',t.packet_id,'sequence',t.sequence,'sha256',t.sha256,'wire',encode(t.wire,'base64'),
   'accepted_at_us',(extract(epoch FROM t.accepted_at)*1000000)::bigint,'receipt_sha256',t.receipt_sha256) ORDER BY t.sequence),'[]'::jsonb) INTO result FROM
   (SELECT q.*,sum(octet_length(q.wire)) OVER(ORDER BY q.sequence) AS page_bytes FROM
    (SELECT * FROM vn_paper_v6.sources WHERE owner_id=b.owner_id AND run_id=b.run_id AND sequence>after_seq ORDER BY sequence LIMIT n) q) t
   WHERE t.page_bytes<=8388608;
  RETURN result;
 ELSIF operation='control' THEN
  key_id=(body->>'request_id')::uuid;
  SELECT * INTO c FROM vn_paper_v6.controls WHERE owner_id=b.owner_id AND run_id=b.run_id AND request_id=key_id;
  IF FOUND THEN IF c.action IS DISTINCT FROM body->>'action' THEN RAISE EXCEPTION 'paper_original_conflict'; END IF;
  ELSE
   INSERT INTO vn_paper_v6.controls(owner_id,run_id,request_id,action) VALUES(b.owner_id,b.run_id,key_id,body->>'action') RETURNING * INTO STRICT c;
   UPDATE vn_paper_v6.runs SET bytes=bytes+512 WHERE owner_id=b.owner_id AND run_id=b.run_id RETURNING * INTO STRICT r;
  END IF;
  RETURN to_jsonb(c);
 ELSIF operation='latest_control' THEN
  SELECT * INTO c FROM vn_paper_v6.controls WHERE owner_id=b.owner_id AND run_id=b.run_id ORDER BY sequence DESC LIMIT 1;
  RETURN CASE WHEN FOUND THEN to_jsonb(c) ELSE 'null'::jsonb END;

 ELSE RAISE EXCEPTION 'paper_operation_refused';
 END IF;
END $f$;
DO $post$
DECLARE original pg_temp.paper_v18_original%ROWTYPE; p pg_proc%ROWTYPE;
BEGIN
 SELECT * INTO STRICT original FROM pg_temp.paper_v18_original;
 SELECT * INTO STRICT p FROM pg_proc WHERE oid='vn_paper_v6.rpc(text,jsonb)'::regprocedure;
 IF p.oid<>original.oid OR p.proacl IS DISTINCT FROM original.acl OR p.proowner<>'postgres'::regrole OR NOT p.prosecdef
  OR p.proconfig IS DISTINCT FROM ARRAY['search_path=pg_catalog, pg_temp']::text[] THEN RAISE EXCEPTION 'paper_closing_postcondition_refused'; END IF;
END $post$;
COMMIT;
