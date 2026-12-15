-- PAPER-03B: bounded JWT-owner display reads, independent of finite writers.
-- Forward-only addition to the existing exposed vn_read namespace. No v6
-- object, original, grant, writer function or credential is changed. These DTOs
-- are committed display evidence, never a checkpoint or restoration authority.
-- Rollback: revoke the three new authenticated EXECUTE grants; retain originals.
-- Apply only after exact Dashboard target verification and offline acceptance.
BEGIN;
SET LOCAL search_path=pg_catalog,pg_temp;
CREATE TEMPORARY TABLE paper_archive_original(oid oid,acl aclitem[],schema_oid oid,schema_owner oid,
 schema_acl aclitem[],temporary_create boolean,session_role name,roles jsonb,memberships jsonb) ON COMMIT DROP;
DO $guard$
DECLARE p pg_proc%ROWTYPE; namespace pg_namespace%ROWTYPE; principal record; roles jsonb; memberships jsonb;
BEGIN
 SELECT * INTO STRICT namespace FROM pg_namespace WHERE nspname='vn_read';
 IF namespace.nspowner<>'vn_contract_owner'::regrole
  OR EXISTS(SELECT 1 FROM aclexplode(coalesce(namespace.nspacl,acldefault('n',namespace.nspowner))) AS a
   WHERE a.privilege_type='CREATE' AND (a.grantee NOT IN(namespace.nspowner,'postgres'::regrole::oid)
    OR a.grantor NOT IN(namespace.nspowner,'postgres'::regrole::oid))) THEN
  RAISE EXCEPTION 'paper_archive_schema_authority_refused'; END IF;
 -- Managed postgres has schema USAGE but does not inherit the trusted owner's
 -- CREATE right. Never add USAGE or a role membership to repair that context.
 IF NOT has_schema_privilege('postgres',namespace.oid,'USAGE')
  OR (NOT has_schema_privilege('postgres',namespace.oid,'CREATE') AND (
   NOT pg_has_role('postgres',namespace.nspowner,'MEMBER')
   OR pg_has_role('postgres',namespace.nspowner,'USAGE')
   OR NOT pg_has_role('postgres',namespace.nspowner,'SET'))) THEN
  RAISE EXCEPTION 'paper_archive_schema_authority_refused'; END IF;
 FOR principal IN SELECT oid FROM pg_roles WHERE rolname IN('anon','authenticated','service_role') LOOP
  IF has_schema_privilege(principal.oid,namespace.oid,'CREATE')
   OR pg_has_role(principal.oid,namespace.nspowner,'MEMBER') OR pg_has_role(principal.oid,'postgres'::regrole::oid,'MEMBER') THEN
   RAISE EXCEPTION 'paper_archive_schema_authority_refused'; END IF;
 END LOOP;
 -- An existing overload with default arguments can intercept or make a
 -- schema-qualified helper call ambiguous. No prior object with these new
 -- basenames is accepted, even when its argument signature differs.
 IF EXISTS(SELECT 1 FROM pg_proc WHERE pronamespace=namespace.oid AND proname IN(
  '_paper_v6_archive_tags','_paper_v6_archive_unique','_paper_v6_archive_candidate','_paper_v6_archive_boundary',
  'paper_v6_directory','paper_v6_summary','paper_v6_history')) THEN
  RAISE EXCEPTION 'paper_archive_name_collision_refused'; END IF;
 SELECT * INTO STRICT p FROM pg_proc WHERE oid='vn_paper_v6.rpc(text,jsonb)'::regprocedure;
 IF current_user<>'postgres' OR session_user<>'postgres' OR to_regnamespace('vn_read') IS NULL
  OR p.proowner<>'postgres'::regrole OR NOT p.prosecdef
  OR p.proconfig IS DISTINCT FROM ARRAY['search_path=pg_catalog, pg_temp']::text[]
  OR encode(sha256(convert_to(p.prosrc,'UTF8')),'hex')<>'68b4e05da3ca906562687318578978d167af8c7ba24df6dff1f9c80156e9d60a' THEN
  RAISE EXCEPTION 'paper_archive_original_mismatch'; END IF;
 SELECT jsonb_agg(jsonb_build_array(r.oid::text,r.rolname,r.rolsuper,r.rolinherit,r.rolcreaterole,r.rolcreatedb,
  r.rolcanlogin,r.rolreplication,r.rolbypassrls,r.rolconnlimit,r.rolvaliduntil::text,r.rolconfig) ORDER BY r.oid)
  INTO roles FROM pg_roles AS r WHERE r.oid IN(namespace.nspowner,'postgres'::regrole::oid);
 SELECT coalesce(jsonb_agg(jsonb_build_array(m.roleid::text,m.member::text,m.grantor::text,
  m.admin_option,m.inherit_option,m.set_option) ORDER BY m.roleid,m.member,m.grantor),'[]'::jsonb)
  INTO memberships FROM pg_auth_members AS m
  WHERE m.roleid IN(namespace.nspowner,'postgres'::regrole::oid) OR m.member IN(namespace.nspowner,'postgres'::regrole::oid);
 INSERT INTO pg_temp.paper_archive_original VALUES(p.oid,p.proacl,namespace.oid,namespace.nspowner,
  namespace.nspacl,NOT has_schema_privilege('postgres',namespace.oid,'CREATE'),session_user::name,roles,memberships);
END $guard$;

-- Grant only the missing CREATE bit under the existing trusted SET capability.
-- These fixed role switches do not change session_user, memberships or defaults.
-- The catalog change remains uncommitted and is removed before final checks.
DO $schema_create$
DECLARE original pg_temp.paper_archive_original%ROWTYPE; namespace pg_namespace%ROWTYPE;
BEGIN
 SELECT * INTO STRICT original FROM pg_temp.paper_archive_original;
 SELECT * INTO STRICT namespace FROM pg_namespace WHERE oid=original.schema_oid;
 IF current_user<>'postgres' OR session_user::name IS DISTINCT FROM original.session_role
  OR namespace.nspname<>'vn_read' OR namespace.nspowner<>original.schema_owner
  OR namespace.nspacl IS DISTINCT FROM original.schema_acl THEN
  RAISE EXCEPTION 'paper_archive_schema_original_refused'; END IF;
 IF original.temporary_create THEN
  IF has_schema_privilege('postgres',original.schema_oid,'CREATE') THEN
   RAISE EXCEPTION 'paper_archive_schema_original_refused'; END IF;
  EXECUTE 'SET LOCAL ROLE vn_contract_owner';
  EXECUTE 'GRANT CREATE ON SCHEMA vn_read TO postgres';
  EXECUTE 'SET LOCAL ROLE postgres';
 END IF;
 IF current_user<>'postgres' OR NOT has_schema_privilege('postgres',original.schema_oid,'CREATE') THEN
  RAISE EXCEPTION 'paper_archive_schema_create_refused'; END IF;
END $schema_create$;

-- Private structural validator. Values remain tagged exactly as in numeric_wire;
-- in particular no binary64-to-decimal cast changes an assessment or genome.
CREATE FUNCTION vn_read._paper_v6_archive_tags(value jsonb, depth integer DEFAULT 0)
RETURNS integer LANGUAGE plpgsql IMMUTABLE STRICT SET search_path=pg_catalog,pg_temp AS $f$
DECLARE item record; child jsonb; nodes integer:=1; size integer; tag text; number text; exponent integer;
BEGIN
 IF depth>64 THEN RAISE EXCEPTION 'paper_archive_numeric_refused'; END IF;
 CASE jsonb_typeof(value)
 WHEN 'null','boolean' THEN RETURN nodes;
 WHEN 'string' THEN
  IF octet_length(value#>>'{}')>16384 THEN RAISE EXCEPTION 'paper_archive_numeric_refused'; END IF;
 WHEN 'number' THEN RAISE EXCEPTION 'paper_archive_numeric_refused';
 WHEN 'array' THEN
  IF jsonb_array_length(value)>4096 THEN RAISE EXCEPTION 'paper_archive_numeric_refused'; END IF;
  FOR child IN SELECT v FROM jsonb_array_elements(value) AS a(v) LOOP
   nodes:=nodes+vn_read._paper_v6_archive_tags(child,depth+1);
   IF nodes>20000 THEN RAISE EXCEPTION 'paper_archive_numeric_refused'; END IF;
  END LOOP;
 WHEN 'object' THEN
  SELECT count(*) INTO size FROM jsonb_object_keys(value);
  IF size>4096 THEN RAISE EXCEPTION 'paper_archive_numeric_refused'; END IF;
  IF value ? '$integer' OR value ? '$float64' THEN
   IF size<>1 THEN RAISE EXCEPTION 'paper_archive_numeric_refused'; END IF;
   tag:=CASE WHEN value ? '$integer' THEN '$integer' ELSE '$float64' END;
   number:=value->>tag;
   IF jsonb_typeof(value->tag)<>'string' OR length(number)>100 THEN RAISE EXCEPTION 'paper_archive_numeric_refused'; END IF;
   IF tag='$integer' THEN
    IF number !~ '^(0|-?[1-9][0-9]*)$' OR length(number)>79 THEN RAISE EXCEPTION 'paper_archive_numeric_refused'; END IF;
    IF abs(number::numeric)>=115792089237316195423570985008687907853269984665640564039457584007913129639936::numeric THEN
     RAISE EXCEPTION 'paper_archive_numeric_refused'; END IF;
   ELSIF number ~ '^-?0x0[.]0p[+]0$' THEN NULL;
   ELSIF number ~ '^-?0x0[.][0-9a-f]{13}p-1022$' AND number !~ '^-?0x0[.]0000000000000p-1022$' THEN NULL;
   ELSIF number ~ '^-?0x1[.][0-9a-f]{13}p([+]0|[+][1-9][0-9]{0,3}|-[1-9][0-9]{0,3})$' THEN
    exponent:=split_part(number,'p',2)::integer;
    IF exponent NOT BETWEEN -1022 AND 1023 THEN RAISE EXCEPTION 'paper_archive_numeric_refused'; END IF;
   ELSE RAISE EXCEPTION 'paper_archive_numeric_refused'; END IF;
  ELSE
   FOR item IN SELECT key,val FROM jsonb_each(value) AS a(key,val) LOOP
    IF octet_length(item.key)>16384 THEN RAISE EXCEPTION 'paper_archive_numeric_refused'; END IF;
    nodes:=nodes+1+vn_read._paper_v6_archive_tags(item.val,depth+1);
    IF nodes>20000 THEN RAISE EXCEPTION 'paper_archive_numeric_refused'; END IF;
   END LOOP;
  END IF;
 ELSE RAISE EXCEPTION 'paper_archive_numeric_refused';
 END CASE;
 RETURN nodes;
END $f$;

-- jsonb alone erases duplicate keys. Check the retained JSON before converting.
CREATE FUNCTION vn_read._paper_v6_archive_unique(value json, depth integer DEFAULT 0)
RETURNS void LANGUAGE plpgsql IMMUTABLE STRICT SET search_path=pg_catalog,pg_temp AS $f$
DECLARE child json;
BEGIN
 IF depth>64 THEN RAISE EXCEPTION 'paper_archive_original_refused'; END IF;
 IF json_typeof(value)='object' THEN
  IF EXISTS(SELECT key FROM json_each(value) GROUP BY key HAVING count(*)>1) THEN RAISE EXCEPTION 'paper_archive_original_refused'; END IF;
  FOR child IN SELECT v FROM json_each(value) AS a(k,v) LOOP PERFORM vn_read._paper_v6_archive_unique(child,depth+1); END LOOP;
 ELSIF json_typeof(value)='array' THEN
  FOR child IN SELECT v FROM json_array_elements(value) AS a(v) LOOP PERFORM vn_read._paper_v6_archive_unique(child,depth+1); END LOOP;
 END IF;
END $f$;

CREATE FUNCTION vn_read._paper_v6_archive_candidate(raw bytea, owner_id uuid, run_id uuid,
 command_id uuid, sequence bigint, original_sha256 text)
RETURNS jsonb LANGUAGE plpgsql IMMUTABLE STRICT SET search_path=pg_catalog,pg_temp AS $f$
DECLARE envelope jsonb; candidate jsonb; document json; wire text; fields text[];
BEGIN
 IF octet_length(raw) NOT BETWEEN 1 AND 524288 OR original_sha256 !~ '^[a-f0-9]{64}$'
  OR encode(sha256(raw),'hex')<>original_sha256 THEN RAISE EXCEPTION 'paper_archive_original_refused'; END IF;
 document:=convert_from(raw,'UTF8')::json;
 PERFORM vn_read._paper_v6_archive_unique(document);
 envelope:=document::jsonb;
 SELECT array_agg(key ORDER BY key) INTO fields FROM jsonb_object_keys(envelope) AS a(key);
 IF fields IS DISTINCT FROM ARRAY['candidate_sha256','candidate_wire','command_id','format','owner_id','previous_sha256','run_id','sequence','witness']::text[]
  OR envelope->>'format' IS DISTINCT FROM 'dashboard-prospective-paper-journal-v1'
  OR envelope->>'owner_id' IS DISTINCT FROM owner_id::text OR envelope->>'run_id' IS DISTINCT FROM run_id::text
  OR envelope->>'command_id' IS DISTINCT FROM command_id::text OR envelope->>'sequence' IS DISTINCT FROM sequence::text
  OR jsonb_typeof(envelope->'candidate_wire') IS DISTINCT FROM 'string'
  OR coalesce(envelope->>'candidate_sha256' !~ '^[a-f0-9]{64}$',true)
  OR (sequence=1 AND envelope->'previous_sha256'<>'null'::jsonb)
  OR (sequence>1 AND coalesce(envelope->>'previous_sha256' !~ '^[a-f0-9]{64}$',true)) THEN
  RAISE EXCEPTION 'paper_archive_original_refused'; END IF;
 wire:=envelope->>'candidate_wire';
 IF octet_length(wire) NOT BETWEEN 1 AND 262144 OR encode(sha256(convert_to(wire,'UTF8')),'hex')<>envelope->>'candidate_sha256' THEN
  RAISE EXCEPTION 'paper_archive_original_refused'; END IF;
 document:=wire::json; PERFORM vn_read._paper_v6_archive_unique(document); candidate:=document::jsonb;
 PERFORM vn_read._paper_v6_archive_tags(candidate);
 IF candidate->>'format' IS DISTINCT FROM 'ga-jupiter-prospective-transition-research-v3'
  OR candidate#>>'{history,owner_id}' IS DISTINCT FROM owner_id::text OR candidate#>>'{history,run_id}' IS DISTINCT FROM run_id::text
  OR candidate#>>'{transition,after,owner_id}' IS DISTINCT FROM owner_id::text OR candidate#>>'{transition,after,run_id}' IS DISTINCT FROM run_id::text
  OR jsonb_typeof(candidate->'history') IS DISTINCT FROM 'object' OR jsonb_typeof(candidate->'operations') IS DISTINCT FROM 'array'
  OR jsonb_array_length(candidate->'operations')>33
  OR jsonb_typeof(candidate#>'{transition,after}') IS DISTINCT FROM 'object'
  OR candidate#>>'{transition,evidence,kind}' NOT IN('bootstrap','protective','decision','control','epoch_rollover')
  OR candidate#>>'{transition,evidence,kind}' IS NULL THEN RAISE EXCEPTION 'paper_archive_original_refused'; END IF;
 RETURN jsonb_build_object('candidate',candidate,'previous_sha256',envelope->'previous_sha256','candidate_sha256',envelope->'candidate_sha256');
EXCEPTION WHEN OTHERS THEN RAISE EXCEPTION 'paper_archive_original_refused' USING ERRCODE='22023';
END $f$;

CREATE FUNCTION vn_read._paper_v6_archive_boundary(run uuid, cutoff bigint, cutoff_sha256 text)
RETURNS jsonb LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $f$
DECLARE v_owner uuid:=auth.uid(); r vn_paper_v6.runs%ROWTYPE; selected bigint; digest text; original bytea;
BEGIN
 IF v_owner IS NULL THEN RAISE EXCEPTION 'paper_archive_auth_required' USING ERRCODE='42501'; END IF;
 IF run IS NULL THEN RAISE EXCEPTION 'paper_archive_run_unavailable'; END IF;
 SELECT * INTO r FROM vn_paper_v6.runs AS x WHERE x.owner_id=v_owner AND x.run_id=run;
 IF NOT FOUND THEN RAISE EXCEPTION 'paper_archive_run_unavailable'; END IF;
 IF r.protocol_version<>18 THEN RAISE EXCEPTION 'paper_archive_protocol_refused'; END IF;
 selected:=coalesce(cutoff,r.revision);
 IF selected<0 OR selected>r.revision OR (cutoff IS NULL AND cutoff_sha256 IS NOT NULL)
  OR (selected=0 AND cutoff_sha256 IS NOT NULL)
  OR (cutoff IS NOT NULL AND selected>0 AND coalesce(cutoff_sha256 !~ '^[a-f0-9]{64}$',true)) THEN
  RAISE EXCEPTION 'paper_archive_cutoff_refused' USING ERRCODE='22023'; END IF;
 IF selected=0 THEN digest:=NULL;
 ELSE
  SELECT x.sha256,x.wire INTO digest,original FROM vn_paper_v6.entries AS x
   WHERE x.owner_id=v_owner AND x.run_id=run AND x.sequence=selected;
  IF NOT FOUND OR encode(sha256(original),'hex') IS DISTINCT FROM digest
   OR (cutoff IS NOT NULL AND digest IS DISTINCT FROM cutoff_sha256) THEN RAISE EXCEPTION 'paper_archive_cutoff_refused'; END IF;
 END IF;
 IF selected=r.revision AND digest IS DISTINCT FROM r.head THEN RAISE EXCEPTION 'paper_archive_cutoff_refused'; END IF;
 RETURN jsonb_build_object('version',1,'format','dashboard-paper-owner-archive-v1','owner_id',v_owner,'run_id',run,'protocol',18,
  'through_sequence',selected::text,'through_sha256',digest,'is_current_head',selected=r.revision,
  'closing',jsonb_build_object('phase',r.closing_phase,'reason',r.closing_reason,'request_id',r.closing_request_id));
END $f$;

CREATE FUNCTION vn_read.paper_v6_directory(after_run_id uuid DEFAULT NULL, through_run_id uuid DEFAULT NULL,
 max_rows integer DEFAULT 25, max_bytes integer DEFAULT 65536)
RETURNS jsonb LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $f$
DECLARE v_owner uuid:=auth.uid(); cutoff uuid; row record; result jsonb; candidate jsonb; data jsonb;
 records jsonb:='[]'::jsonb; more boolean:=false;
BEGIN
 IF v_owner IS NULL THEN RAISE EXCEPTION 'paper_archive_auth_required' USING ERRCODE='42501'; END IF;
 IF max_rows IS NULL OR max_rows NOT BETWEEN 1 AND 100 OR max_bytes IS NULL OR max_bytes NOT BETWEEN 512 AND 262144 THEN
  RAISE EXCEPTION 'paper_archive_page_refused' USING ERRCODE='22023'; END IF;
 SELECT x.run_id INTO cutoff FROM vn_paper_v6.runs AS x WHERE x.owner_id=v_owner ORDER BY x.run_id DESC LIMIT 1;
 cutoff:=coalesce(through_run_id,cutoff);
 IF after_run_id IS NOT NULL AND (cutoff IS NULL OR after_run_id>cutoff) THEN RAISE EXCEPTION 'paper_archive_cursor_refused'; END IF;
 result:=jsonb_build_object('version',1,'format','dashboard-paper-owner-archive-v1','owner_id',v_owner,
  'through_run_id',cutoff,'next_run_id',NULL,'has_more',false,'records',records);
 FOR row IN SELECT x.* FROM vn_paper_v6.runs AS x WHERE x.owner_id=v_owner AND x.run_id<=cutoff
  AND (after_run_id IS NULL OR x.run_id>after_run_id) ORDER BY x.run_id LIMIT max_rows+1 LOOP
  IF jsonb_array_length(records)=max_rows THEN more:=true; EXIT; END IF;
  IF row.protocol_version<>18 THEN RAISE EXCEPTION 'paper_archive_protocol_refused'; END IF;
  data:=jsonb_build_object('run_id',row.run_id,'protocol',18,'sequence',row.revision::text,'head_sha256',row.head,
   'closing',jsonb_build_object('phase',row.closing_phase,'reason',row.closing_reason,'request_id',row.closing_request_id));
  -- false is one byte longer than true; reserve the larger final envelope.
  candidate:=result||jsonb_build_object('records',records||jsonb_build_array(data),'next_run_id',row.run_id,'has_more',false);
  IF octet_length(candidate::text)>max_bytes THEN
   IF records='[]'::jsonb THEN RAISE EXCEPTION 'paper_archive_record_exceeds_page'; END IF;
   more:=true; EXIT;
  END IF;
  records:=candidate->'records'; result:=candidate;
 END LOOP;
 result:=result||jsonb_build_object('has_more',more);
 IF octet_length(result::text)>max_bytes THEN RAISE EXCEPTION 'paper_archive_record_exceeds_page'; END IF;
 RETURN result;
END $f$;

CREATE FUNCTION vn_read.paper_v6_summary(run uuid, through_sequence bigint DEFAULT NULL,
 through_sha256 text DEFAULT NULL, max_bytes integer DEFAULT 262144)
RETURNS jsonb LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $f$
DECLARE result jsonb; e vn_paper_v6.entries%ROWTYPE; parsed jsonb; state jsonb; provenance jsonb; projection jsonb;
BEGIN
 IF max_bytes IS NULL OR max_bytes NOT BETWEEN 512 AND 262144 THEN RAISE EXCEPTION 'paper_archive_page_refused' USING ERRCODE='22023'; END IF;
 result:=vn_read._paper_v6_archive_boundary(run,through_sequence,through_sha256);
 IF result->>'through_sequence'='0' THEN result:=result||jsonb_build_object('record',NULL,'projection',NULL);
 ELSE
  SELECT * INTO STRICT e FROM vn_paper_v6.entries AS x WHERE x.owner_id=(result->>'owner_id')::uuid AND x.run_id=run AND x.sequence=(result->>'through_sequence')::bigint;
  parsed:=vn_read._paper_v6_archive_candidate(e.wire,e.owner_id,e.run_id,e.command_id,e.sequence,e.sha256);
  state:=parsed#>'{candidate,transition,after}';
  projection:=jsonb_build_object('status',state->'status','reserve',state->'reserve','accounts',state->'accounts','positions',state->'positions',
   'members',state#>'{engine,members}','generation',state#>'{engine,generation}','search_epoch',state#>'{engine,lifecycle,search_epoch}',
   'last_quote',state#>'{source,last_quote}');
  provenance:=jsonb_build_object('sequence',e.sequence::text,'command_id',e.command_id,'entry_sha256',e.sha256,
   'candidate_sha256',parsed->'candidate_sha256','previous_sha256',parsed->'previous_sha256',
   'accepted_at_us',floor(extract(epoch FROM e.accepted_at)*1000000)::bigint::text,'kind',parsed#>'{candidate,transition,evidence,kind}');
  result:=result||jsonb_build_object('record',provenance,'projection',projection);
 END IF;
 IF octet_length(result::text)>max_bytes THEN RAISE EXCEPTION 'paper_archive_record_exceeds_page'; END IF;
 RETURN result;
END $f$;

CREATE FUNCTION vn_read.paper_v6_history(run uuid, through_sequence bigint, through_sha256 text,
 after_sequence bigint DEFAULT 0, max_rows integer DEFAULT 25, max_bytes integer DEFAULT 65536)
RETURNS jsonb LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $f$
DECLARE result jsonb; candidate jsonb; parsed jsonb; record jsonb; e vn_paper_v6.entries%ROWTYPE;
 records jsonb:='[]'::jsonb; next_sequence bigint:=after_sequence; previous text; more boolean:=false;
BEGIN
 IF through_sequence IS NULL OR after_sequence IS NULL OR after_sequence<0 OR after_sequence>through_sequence
  OR max_rows IS NULL OR max_rows NOT BETWEEN 1 AND 100 OR max_bytes IS NULL OR max_bytes NOT BETWEEN 512 AND 262144 THEN
  RAISE EXCEPTION 'paper_archive_page_refused' USING ERRCODE='22023'; END IF;
 result:=vn_read._paper_v6_archive_boundary(run,through_sequence,through_sha256);
 IF after_sequence>0 THEN
  SELECT x.sha256 INTO previous FROM vn_paper_v6.entries AS x WHERE x.owner_id=(result->>'owner_id')::uuid AND x.run_id=run AND x.sequence=after_sequence;
  IF NOT FOUND THEN RAISE EXCEPTION 'paper_archive_history_gap'; END IF;
 END IF;
 result:=result||jsonb_build_object('next_sequence',after_sequence::text,'has_more',false,'records',records);
 FOR e IN SELECT x.* FROM vn_paper_v6.entries AS x WHERE x.owner_id=(result->>'owner_id')::uuid AND x.run_id=run
  AND x.sequence>after_sequence AND x.sequence<=through_sequence ORDER BY x.sequence LIMIT max_rows+1 LOOP
  IF e.sequence<>next_sequence+1 THEN RAISE EXCEPTION 'paper_archive_history_gap'; END IF;
  IF jsonb_array_length(records)=max_rows THEN more:=true; EXIT; END IF;
  parsed:=vn_read._paper_v6_archive_candidate(e.wire,e.owner_id,e.run_id,e.command_id,e.sequence,e.sha256);
  IF parsed->>'previous_sha256' IS DISTINCT FROM previous THEN RAISE EXCEPTION 'paper_archive_history_gap'; END IF;
  record:=jsonb_build_object('sequence',e.sequence::text,'command_id',e.command_id,'entry_sha256',e.sha256,
   'candidate_sha256',parsed->'candidate_sha256','previous_sha256',parsed->'previous_sha256',
   'accepted_at_us',floor(extract(epoch FROM e.accepted_at)*1000000)::bigint::text,
   'kind',parsed#>'{candidate,transition,evidence,kind}','data',parsed#>'{candidate,history}','operations',parsed#>'{candidate,operations}');
  candidate:=result||jsonb_build_object('records',records||jsonb_build_array(record),'next_sequence',e.sequence::text,'has_more',false);
  IF octet_length(candidate::text)>max_bytes THEN
   IF records='[]'::jsonb THEN RAISE EXCEPTION 'paper_archive_record_exceeds_page'; END IF;
   more:=true; EXIT;
  END IF;
  records:=candidate->'records'; result:=candidate; next_sequence:=e.sequence; previous:=e.sha256;
 END LOOP;
 IF NOT more AND next_sequence<>through_sequence THEN RAISE EXCEPTION 'paper_archive_history_gap'; END IF;
 result:=result||jsonb_build_object('has_more',more);
 IF octet_length(result::text)>max_bytes THEN RAISE EXCEPTION 'paper_archive_record_exceeds_page'; END IF;
 RETURN result;
END $f$;

-- All helpers remain private. Only three curated, SELECT-only entrypoints are
-- callable by a verified Auth user. No raw table/column or permanent schema privilege changes.
REVOKE ALL ON FUNCTION vn_read._paper_v6_archive_tags(jsonb,integer),vn_read._paper_v6_archive_unique(json,integer),
 vn_read._paper_v6_archive_candidate(bytea,uuid,uuid,uuid,bigint,text),vn_read._paper_v6_archive_boundary(uuid,bigint,text),
 vn_read.paper_v6_directory(uuid,uuid,integer,integer),vn_read.paper_v6_summary(uuid,bigint,text,integer),
 vn_read.paper_v6_history(uuid,bigint,text,bigint,integer,integer) FROM PUBLIC,anon,authenticated,service_role;
GRANT EXECUTE ON FUNCTION vn_read.paper_v6_directory(uuid,uuid,integer,integer),vn_read.paper_v6_summary(uuid,bigint,text,integer),
 vn_read.paper_v6_history(uuid,bigint,text,bigint,integer,integer) TO authenticated;
DO $schema_restore$
DECLARE original pg_temp.paper_archive_original%ROWTYPE;
BEGIN
 SELECT * INTO STRICT original FROM pg_temp.paper_archive_original;
 IF current_user<>'postgres' OR session_user::name IS DISTINCT FROM original.session_role THEN
  RAISE EXCEPTION 'paper_archive_schema_original_refused'; END IF;
 IF original.temporary_create THEN
  EXECUTE 'SET LOCAL ROLE vn_contract_owner';
  EXECUTE 'REVOKE CREATE ON SCHEMA vn_read FROM postgres RESTRICT';
  EXECUTE 'SET LOCAL ROLE postgres';
 END IF;
END $schema_restore$;
DO $post$
DECLARE p pg_proc%ROWTYPE; original pg_temp.paper_archive_original%ROWTYPE; namespace pg_namespace%ROWTYPE;
 item record; actual_acl jsonb; expected_acl jsonb; roles jsonb; memberships jsonb;
BEGIN
 SELECT * INTO STRICT original FROM pg_temp.paper_archive_original;
 SELECT * INTO STRICT namespace FROM pg_namespace WHERE nspname='vn_read';
 IF current_user<>'postgres' OR session_user::name IS DISTINCT FROM original.session_role
  OR namespace.oid<>original.schema_oid OR namespace.nspowner<>original.schema_owner
  OR namespace.nspacl IS DISTINCT FROM original.schema_acl
  OR NOT has_schema_privilege('postgres',namespace.oid,'USAGE')
  OR has_schema_privilege('postgres',namespace.oid,'CREATE') IS DISTINCT FROM (NOT original.temporary_create) THEN
  RAISE EXCEPTION 'paper_archive_schema_postcondition_refused'; END IF;
 SELECT jsonb_agg(jsonb_build_array(r.oid::text,r.rolname,r.rolsuper,r.rolinherit,r.rolcreaterole,r.rolcreatedb,
  r.rolcanlogin,r.rolreplication,r.rolbypassrls,r.rolconnlimit,r.rolvaliduntil::text,r.rolconfig) ORDER BY r.oid)
  INTO roles FROM pg_roles AS r WHERE r.oid IN(original.schema_owner,'postgres'::regrole::oid);
 SELECT coalesce(jsonb_agg(jsonb_build_array(m.roleid::text,m.member::text,m.grantor::text,
  m.admin_option,m.inherit_option,m.set_option) ORDER BY m.roleid,m.member,m.grantor),'[]'::jsonb)
  INTO memberships FROM pg_auth_members AS m
  WHERE m.roleid IN(original.schema_owner,'postgres'::regrole::oid) OR m.member IN(original.schema_owner,'postgres'::regrole::oid);
 IF roles IS DISTINCT FROM original.roles OR memberships IS DISTINCT FROM original.memberships THEN
  RAISE EXCEPTION 'paper_archive_role_postcondition_refused'; END IF;
 SELECT * INTO STRICT p FROM pg_proc WHERE oid='vn_paper_v6.rpc(text,jsonb)'::regprocedure;
 IF p.oid<>original.oid OR p.proacl IS DISTINCT FROM original.acl OR p.proowner<>'postgres'::regrole OR NOT p.prosecdef
  OR p.proconfig IS DISTINCT FROM ARRAY['search_path=pg_catalog, pg_temp']::text[]
  OR encode(sha256(convert_to(p.prosrc,'UTF8')),'hex')<>'68b4e05da3ca906562687318578978d167af8c7ba24df6dff1f9c80156e9d60a' THEN
  RAISE EXCEPTION 'paper_archive_postcondition_refused'; END IF;
 -- CREATE FUNCTION can inherit owner-wide or schema-specific default grants.
 -- Refuse unexpected ACLs atomically; never change defaults or revoke an
 -- unreviewed role's grants. Null ACL means PostgreSQL's default, not private.
 FOR item IN SELECT * FROM (VALUES
  ('vn_read._paper_v6_archive_tags(jsonb,integer)',false,'i',true,false),
  ('vn_read._paper_v6_archive_unique(json,integer)',false,'i',true,false),
  ('vn_read._paper_v6_archive_candidate(bytea,uuid,uuid,uuid,bigint,text)',false,'i',true,false),
  ('vn_read._paper_v6_archive_boundary(uuid,bigint,text)',true,'s',false,false),
  ('vn_read.paper_v6_directory(uuid,uuid,integer,integer)',true,'s',false,true),
  ('vn_read.paper_v6_summary(uuid,bigint,text,integer)',true,'s',false,true),
  ('vn_read.paper_v6_history(uuid,bigint,text,bigint,integer,integer)',true,'s',false,true)
 ) AS expected(signature,definer,volatility,is_strict,entrypoint) LOOP
  SELECT * INTO STRICT p FROM pg_proc WHERE oid=to_regprocedure(item.signature);
  IF p.proowner<>'postgres'::regrole OR p.proconfig IS DISTINCT FROM ARRAY['search_path=pg_catalog, pg_temp']::text[]
   OR p.prosecdef IS DISTINCT FROM item.definer OR p.provolatile::text<>item.volatility
   OR p.proisstrict IS DISTINCT FROM item.is_strict OR p.prokind<>'f' OR p.proretset OR p.proleakproof THEN
   RAISE EXCEPTION 'paper_archive_function_postcondition_refused'; END IF;
  SELECT coalesce(jsonb_agg(jsonb_build_array(a.grantor::text,a.grantee::text,a.privilege_type,a.is_grantable)
   ORDER BY a.grantee,a.grantor,a.privilege_type,a.is_grantable),'[]'::jsonb) INTO actual_acl
   FROM aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) AS a;
  SELECT jsonb_agg(jsonb_build_array(p.proowner::text,a.grantee::text,'EXECUTE',false) ORDER BY a.grantee) INTO expected_acl
   FROM (SELECT 'postgres'::regrole::oid AS grantee UNION ALL SELECT 'authenticated'::regrole::oid WHERE item.entrypoint) AS a;
  IF actual_acl IS DISTINCT FROM expected_acl THEN RAISE EXCEPTION 'paper_archive_acl_postcondition_refused'; END IF;
 END LOOP;
END $post$;
COMMIT;
