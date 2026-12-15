-- Prepared PAPER-03B presentation rollback. No production application implied.
-- Verify exact Dashboard target before use. Close only this new API surface;
-- preserve all v6 originals, writer OID/body/ACL and every prior vn_read object.
BEGIN;
SET LOCAL search_path=pg_catalog,pg_temp;
DO $guard$
DECLARE item record; p pg_proc%ROWTYPE; entrypoint boolean; definer boolean; actual_acl jsonb; owner_acl jsonb; api_acl jsonb;
BEGIN
 IF current_user<>'postgres' THEN RAISE EXCEPTION 'paper_archive_rollback_owner_refused'; END IF;
 FOR item IN SELECT * FROM (VALUES
 ('vn_read._paper_v6_archive_tags(jsonb,integer)','3be33ceb4ac5cbd7abd1ae3f9fb8da2c0695d3451d05729c61b38cf87cef603e'),
 ('vn_read._paper_v6_archive_unique(json,integer)','70d833c497b915243b1d0e28dfb934c8ac9e9f120aa8d3479c6f1358cb447bf1'),
 ('vn_read._paper_v6_archive_candidate(bytea,uuid,uuid,uuid,bigint,text)','9fb5e4ea180b6bf2f96a484ac80dcf1a9cb778e10dd872e98c2c6a951e2ddde6'),
 ('vn_read._paper_v6_archive_boundary(uuid,bigint,text)','c016b6fea7e763c54a3bef7b152bbe89e8eaf6d4fe9196b606183708dc3eae35'),
 ('vn_read.paper_v6_directory(uuid,uuid,integer,integer)','3968e4c2b6c6680d0b92840ecaca5cb0a27692a4698eeba4b3eabbd3e4be89d5'),
 ('vn_read.paper_v6_summary(uuid,bigint,text,integer)','936f6e2d5efde050c9d6ecef47a373144d305195faec7a7d07aef9740766806c'),
 ('vn_read.paper_v6_history(uuid,bigint,text,bigint,integer,integer)','e7182eda57d352b2c550942b38b2541ca32b27bb1d3ea453101122af030155e0')) AS expected(signature,body_sha256) LOOP
  SELECT * INTO STRICT p FROM pg_proc WHERE oid=to_regprocedure(item.signature);
  IF p.proowner<>'postgres'::regrole OR p.proconfig IS DISTINCT FROM ARRAY['search_path=pg_catalog, pg_temp']::text[]
   OR encode(sha256(convert_to(p.prosrc,'UTF8')),'hex')<>item.body_sha256 THEN
   RAISE EXCEPTION 'paper_archive_rollback_original_refused'; END IF;
  entrypoint:=item.signature IN('vn_read.paper_v6_directory(uuid,uuid,integer,integer)',
   'vn_read.paper_v6_summary(uuid,bigint,text,integer)','vn_read.paper_v6_history(uuid,bigint,text,bigint,integer,integer)');
  definer:=entrypoint OR item.signature='vn_read._paper_v6_archive_boundary(uuid,bigint,text)';
  IF p.prosecdef IS DISTINCT FROM definer OR p.provolatile::text IS DISTINCT FROM (CASE WHEN definer THEN 's' ELSE 'i' END)
   OR p.proisstrict IS DISTINCT FROM (NOT definer) OR p.prokind<>'f' OR p.proretset OR p.proleakproof THEN
   RAISE EXCEPTION 'paper_archive_rollback_original_refused'; END IF;
  SELECT coalesce(jsonb_agg(jsonb_build_array(a.grantor::text,a.grantee::text,a.privilege_type,a.is_grantable)
   ORDER BY a.grantee,a.grantor,a.privilege_type,a.is_grantable),'[]'::jsonb) INTO actual_acl
   FROM aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) AS a;
  owner_acl:=jsonb_build_array(jsonb_build_array(p.proowner::text,p.proowner::text,'EXECUTE',false));
  SELECT jsonb_agg(jsonb_build_array(p.proowner::text,a.grantee::text,'EXECUTE',false) ORDER BY a.grantee) INTO api_acl
   FROM (SELECT 'postgres'::regrole::oid AS grantee UNION ALL SELECT 'authenticated'::regrole::oid) AS a;
  -- Owner-only also admits an already revoked, otherwise identical API.
  IF actual_acl IS DISTINCT FROM owner_acl AND (NOT entrypoint OR actual_acl IS DISTINCT FROM api_acl) THEN
   RAISE EXCEPTION 'paper_archive_rollback_acl_refused'; END IF;
 END LOOP;
END $guard$;
REVOKE ALL ON FUNCTION
 vn_read._paper_v6_archive_tags(jsonb,integer),
 vn_read._paper_v6_archive_unique(json,integer),
 vn_read._paper_v6_archive_candidate(bytea,uuid,uuid,uuid,bigint,text),
 vn_read._paper_v6_archive_boundary(uuid,bigint,text),
 vn_read.paper_v6_directory(uuid,uuid,integer,integer),
 vn_read.paper_v6_summary(uuid,bigint,text,integer),
 vn_read.paper_v6_history(uuid,bigint,text,bigint,integer,integer)
 FROM PUBLIC,anon,authenticated,service_role;
COMMIT;
