-- Test fixtures rollback automatically; run in a safe DB environment after the corresponding migration.
do $test$
declare uid uuid; aid uuid; eid0 uuid; eid1 uuid; wrongid uuid; k record; events jsonb; r jsonb; plan text; before_retry int; wrongopt int; no_prev boolean;
begin
 begin
  select lesson_id,content_version,keys,option_counts,prerequisite into k from learning_private.offline_xp_keys_v117 where lesson_id='vp-v073-2623';
  if not found or k.prerequisite is null or cardinality(k.keys)<>2 then raise exception 'Test case unavailable';end if;
  foreach plan in array array['free','plus'] loop
   uid:=gen_random_uuid();aid:=gen_random_uuid();eid0:=gen_random_uuid();eid1:=gen_random_uuid();
   insert into auth.users(id,email,aud,role,created_at,updated_at) values(uid,'xp-test-'||uid::text||'@example.invalid','authenticated','authenticated',now(),now());
   insert into public.learning_profiles(user_id,display_name,status) values(uid,'Internal XP rollback test','enabled') on conflict(user_id) do update set status='enabled';
   if plan='plus' then insert into public.learning_subscriptions(user_id,active,expires_at) values(uid,true,now()+interval '1 day') on conflict(user_id) do update set active=true,expires_at=excluded.expires_at;end if;
   perform set_config('request.jwt.claim.sub',uid::text,true);
   perform set_config('request.jwt.claims',jsonb_build_object('sub',uid::text,'role','authenticated')::text,true);
   if auth.uid() is distinct from uid then raise exception 'Test identity mismatch';end if;
   if learning_private.prerequisite_met_v2(uid,k.prerequisite) then raise exception 'Test did not start locked';end if;
   events:=jsonb_build_array(jsonb_build_object('eventId',eid0::text,'attemptId',aid::text,'lessonId',k.lesson_id,'contentVersion',k.content_version,'occurredAt',to_char(clock_timestamp() at time zone 'UTC','YYYY-MM-DD"T"HH24:MI:SS"Z"'),'questionIndex',0,'option',k.keys[1]),jsonb_build_object('eventId',eid1::text,'attemptId',aid::text,'lessonId',k.lesson_id,'contentVersion',k.content_version,'occurredAt',to_char(clock_timestamp() at time zone 'UTC','YYYY-MM-DD"T"HH24:MI:SS"Z"'),'questionIndex',1,'option',k.keys[2]));
   r:=public.learning_sync_offline_v1(events);
   if r->>'accepted' is distinct from 'true' or jsonb_array_length(r->'acknowledged_event_ids')<>2 or r->'state'->>'plan' is distinct from plan then raise exception 'Failed valid offline replay for %: %',plan,r->>'reason'; end if;
   select coalesce(sum(xp),0) into before_retry from public.learning_xp_events where user_id=uid;
   if before_retry<>50 then raise exception 'Wrong XP for %: %',plan,before_retry;end if;
   if exists(select 1 from public.learning_lesson_progress where user_id=uid and lesson_id=k.prerequisite) then raise exception 'Prerequisite falsely completed';end if;
   r:=public.learning_sync_offline_v1(events);
   if r->>'accepted' is distinct from 'true' or jsonb_array_length(r->'acknowledged_event_ids')<>2 or (select coalesce(sum(xp),0) from public.learning_xp_events where user_id=uid)<>before_retry then raise exception 'Duplicate reward on retry';end if;
   wrongid:=gen_random_uuid(); wrongopt:=(k.keys[1]+1)%k.option_counts[1];
   r:=public.learning_sync_offline_v1(jsonb_build_array(jsonb_build_object('eventId',wrongid::text,'attemptId',gen_random_uuid()::text,'lessonId',k.lesson_id,'contentVersion',k.content_version,'occurredAt',to_char(clock_timestamp() at time zone 'UTC','YYYY-MM-DD"T"HH24:MI:SS"Z"'),'questionIndex',0,'option',wrongopt)));
   if r->>'accepted' is distinct from 'true' then raise exception 'Wrong answer not processed';end if;
   if plan='free' and (r->'state'->>'hearts')::integer<>4 then raise exception 'Free heart decrement failed';end if;
   if plan='plus' and r->'state'->>'unlimited' is distinct from 'true' then raise exception 'Plus unlimited failed';end if;
   r:=public.learning_sync_offline_v1(jsonb_build_array(jsonb_build_object('eventId',gen_random_uuid()::text,'attemptId',gen_random_uuid()::text,'lessonId','unknown-xp-test-key','contentVersion',k.content_version,'occurredAt',to_char(clock_timestamp() at time zone 'UTC','YYYY-MM-DD"T"HH24:MI:SS"Z"'),'questionIndex',0,'option',0)));
   if r->>'reason' is distinct from 'UNAPPROVED_KEY_OR_VERSION' or r->>'accepted' is distinct from 'false' then raise exception 'Unapproved content was accepted';end if;
  end loop;
  -- A nested rollback removes all synthetic accounts, XP, and receipts even when all assertions pass.
  raise exception using errcode='PT001',message='Test passed; rollback synthetic data';
 exception when sqlstate 'PT001' then null;
 end;
end $test$;
do $test$
declare uid uuid; aid uuid; k record; events jsonb; r jsonb; plan text; prefix text; prefixes text[]:=array['vp-v073-','challenge-courses-challenge-','challenge-terms-','challenge-sple-training-','challenge-calculation-practice-','challenge-ddi-challenge-','challenge-section-pharmacology-therapeutics-','challenge-section-clinical-cases-','challenge-section-patient-counseling-','challenge-section-adverse-effects-','challenge-section-prescription-analysis-','challenge-section-mixed-exam-'];
begin
 begin
  foreach plan in array array['free','plus'] loop
   uid:=gen_random_uuid();
   insert into auth.users(id,email,aud,role,created_at,updated_at) values(uid,'xp-test-'||uid::text||'@example.invalid','authenticated','authenticated',now(),now());
   insert into public.learning_profiles(user_id,display_name,status) values(uid,'Internal XP rollback test','enabled') on conflict(user_id) do update set status='enabled';
   if plan='plus' then insert into public.learning_subscriptions(user_id,active,expires_at) values(uid,true,now()+interval '1 day') on conflict(user_id) do update set active=true,expires_at=excluded.expires_at;end if;
   perform set_config('request.jwt.claim.sub',uid::text,true);
   perform set_config('request.jwt.claims',jsonb_build_object('sub',uid::text,'role','authenticated')::text,true);
   foreach prefix in array prefixes loop
    select lesson_id,content_version,keys,option_counts,prerequisite into k from learning_private.offline_xp_keys_v117 where lesson_id like prefix||'%' and prerequisite is not null and cardinality(keys) between 1 and 10 order by lesson_id desc limit 1;
    if not found then raise exception 'No test key for %',prefix;end if;
    aid:=gen_random_uuid();
    select jsonb_agg(jsonb_build_object('eventId',gen_random_uuid()::text,'attemptId',aid::text,'lessonId',k.lesson_id,'contentVersion',k.content_version,'occurredAt',to_char(clock_timestamp() at time zone 'UTC','YYYY-MM-DD"T"HH24:MI:SS"Z"'),'questionIndex',i-1,'option',k.keys[i]) order by i) into events from generate_subscripts(k.keys,1) g(i);
    r:=public.learning_sync_offline_v1(events);
    if r->>'accepted' is distinct from 'true' or jsonb_array_length(r->'acknowledged_event_ids')<>cardinality(k.keys) or r->'state'->>'plan' is distinct from plan then raise exception 'Failed % % : %',plan,prefix,r->>'reason';end if;
    if not exists(select 1 from public.learning_lesson_progress where user_id=uid and lesson_id=k.lesson_id and mastered_at is not null) then raise exception 'Progress missing % %',plan,prefix;end if;
   end loop;
  end loop;
  raise exception using errcode='PT001',message='24 test cases passed; rollback synthetic data';
 exception when sqlstate 'PT001' then null;
 end;
end $test$;
select '24 representative section/plan assertions passed; synthetic users rolled back' as result, (select count(*) from auth.users where email like 'xp-test-%@example.invalid') as test_users_left;
