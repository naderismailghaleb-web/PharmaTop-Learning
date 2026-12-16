-- Production server fix; sequential path UI remains unchanged. All approved offline lessons are graded individually, without a prerequisite rejection blocking the queue.
CREATE OR REPLACE FUNCTION learning_private.offline_sync_impl_v1(p_events jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare u uuid:=auth.uid();v_status text;e jsonb;eid uuid;aid uuid;lid text;ver text;qi integer;opt integer;old_payload jsonb;reason text:=null;ack jsonb:='[]'::jsonb;k learning_private.offline_approved_keys_v1%rowtype;a learning_private.offline_attempts_v1%rowtype;h jsonb;correct boolean;at_now timestamptz;score integer;
begin
 if u is null then raise exception 'AUTH_REQUIRED' using errcode='42501';end if;
 select status into v_status from public.learning_profiles where user_id=u for update;
 if not found or v_status is distinct from 'enabled' then raise exception 'ACCOUNT_NOT_ENABLED' using errcode='42501';end if;
 if not exists(select 1 from learning_private.offline_replay_gate_v1 where singleton and enabled) then return jsonb_build_object('accepted',false,'reason','REPLAY_DISABLED');end if;
 if p_events is null or jsonb_typeof(p_events)<>'array' or octet_length(p_events::text)>262144 then return jsonb_build_object('accepted',false,'reason','INVALID_BATCH');end if;
 if jsonb_array_length(p_events) not between 1 and 10 then return jsonb_build_object('accepted',false,'reason','INVALID_BATCH');end if;
 for e in select value from jsonb_array_elements(p_events) loop
 if jsonb_typeof(e)<>'object' or not(e ?& array['eventId','attemptId','lessonId','contentVersion','occurredAt']) or coalesce(e->>'eventId','') !~ '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$' or coalesce(e->>'attemptId','') !~ '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$' or coalesce(e->>'lessonId','') !~ '^[A-Za-z0-9_-]{1,120}$' or coalesce(length(e->>'occurredAt'),0) not between 1 and 40 or coalesce(length(e->>'contentVersion'),0) not between 1 and 40 then reason:='INVALID_EVENT';exit;end if;
 eid:=(e->>'eventId')::uuid;aid:=(e->>'attemptId')::uuid;lid:=e->>'lessonId';ver:=e->>'contentVersion';
 if ack ? (eid::text) then reason:='DUPLICATE_IN_BATCH';exit;end if;
 select payload into old_payload from learning_private.offline_receipts_v1 where user_id=u and event_id=eid;
 if found then if old_payload is distinct from e then reason:='EVENT_ID_CONFLICT';exit;end if;ack:=ack||jsonb_build_array(eid::text);continue;end if;
 if e ? 'kind' then reason:='UNSUPPORTED_EVENT_KIND';exit;end if;
 if jsonb_typeof(e->'questionIndex') is distinct from 'number' or jsonb_typeof(e->'option') is distinct from 'number' or coalesce(e->>'questionIndex','') !~ '^[0-9]{1,5}$' or coalesce(e->>'option','') !~ '^[0-9]{1,5}$' then reason:='INVALID_OPTION';exit;end if;
 qi:=(e->>'questionIndex')::integer;opt:=(e->>'option')::integer;
 select approved.* into k from learning_private.offline_xp_keys_v117 approved join learning_private.lesson_keys_v1 live on live.lesson_id=approved.lesson_id and live.keys=approved.keys and live.option_counts=approved.option_counts and live.prerequisite is not distinct from approved.prerequisite where approved.lesson_id=lid and approved.content_version=ver;
 if not found then reason:='UNAPPROVED_KEY_OR_VERSION';exit;end if;
 if lid like 'rx-%' or lid like 'rx_%' then reason:='UNSUPPORTED_EVENT_KIND';exit;end if;
 if qi>=cardinality(k.keys) or k.keys[qi+1] is null or k.option_counts[qi+1] is null or opt>=k.option_counts[qi+1] or k.keys[qi+1]<0 or k.keys[qi+1]>=k.option_counts[qi+1] then reason:='INVALID_OPTION';exit;end if;
 -- Sequential unlocking remains a UI/path rule. Offline practice is scored against the approved key even if a prior step was not yet synced.
 -- Do not fabricate prerequisite progress. The normal completion, per-answer hearts, score and unique-reward checks below still apply.
 if exists(select 1 from learning_private.heart_answer_events where user_id=u and event_id=eid) or exists(select 1 from learning_private.graded_submissions_v1 where user_id=u and event_id=eid) then reason:='EVENT_ID_CONFLICT';exit;end if;
 select * into a from learning_private.offline_attempts_v1 where user_id=u and attempt_id=aid;
 if not found then if qi<>0 then reason:='QUESTION_OUT_OF_ORDER';exit;end if;a.user_id:=u;a.attempt_id:=aid;a.lesson_id:=lid;a.content_version:=ver;a.key_digest:=k.digest;a.question_index:=0;a.wrong_on_question:=0;a.first_correct:=0;a.finished:=false;end if;
 if a.finished or a.lesson_id<>lid or a.content_version<>ver or a.key_digest<>k.digest or a.question_index<>qi then reason:='QUESTION_OUT_OF_ORDER';exit;end if;
 correct:=opt=k.keys[qi+1];h:=public.learning_record_graded_answer(u,eid,'lessons',correct);
 if not coalesce((h->>'accepted')::boolean,false) then reason:=coalesce(h->>'reason','RETRY');exit;end if;
 if coalesce((h->>'duplicate')::boolean,false) then raise exception 'EVENT_ID_CONFLICT';end if;
 at_now:=clock_timestamp();
 if correct then if a.wrong_on_question=0 then a.first_correct:=a.first_correct+1;end if;insert into public.learning_activity_days(user_id,activity_date) values(u,(at_now at time zone 'Asia/Aden')::date) on conflict do nothing;end if;
 if correct or k.exam_mode then a.question_index:=a.question_index+1;a.wrong_on_question:=0;else a.wrong_on_question:=a.wrong_on_question+1;end if;
 a.finished:=a.question_index=cardinality(k.keys);
 if a.finished then score:=floor(100.0*a.first_correct/cardinality(k.keys))::integer;
 insert into public.learning_lesson_progress(user_id,lesson_id,attempts,best_score,mastered_at,updated_at) values(u,lid,1,score,case when score>=80 then at_now else null end,at_now) on conflict(user_id,lesson_id) do update set attempts=learning_lesson_progress.attempts+1,best_score=greatest(learning_lesson_progress.best_score,excluded.best_score),mastered_at=coalesce(learning_lesson_progress.mastered_at,excluded.mastered_at),updated_at=excluded.updated_at;
 if score>=80 then insert into public.learning_xp_events(user_id,reward_key,activity_type,xp,earned_at) values(u,'lesson:'||lid,'lessons',50,at_now) on conflict do nothing;insert into public.learning_achievements(user_id,achievement_code,earned_at) values(u,'first_lesson',at_now) on conflict do nothing;end if;end if;
 insert into learning_private.offline_attempts_v1(user_id,attempt_id,lesson_id,content_version,key_digest,question_index,wrong_on_question,first_correct,finished) values(u,aid,lid,ver,k.digest,a.question_index,a.wrong_on_question,a.first_correct,a.finished) on conflict(user_id,attempt_id) do update set question_index=excluded.question_index,wrong_on_question=excluded.wrong_on_question,first_correct=excluded.first_correct,finished=excluded.finished;
 insert into learning_private.offline_receipts_v1(user_id,event_id,payload) values(u,eid,e);ack:=ack||jsonb_build_array(eid::text);
 end loop;
 return jsonb_build_object('accepted',jsonb_array_length(ack)>0,'reason',reason,'acknowledged_event_ids',ack,'state',learning_private.heart_state(u,clock_timestamp()),'progress',public.learning_get_progress(),'mastered',public.learning_get_mastered_lessons());
end $function$
;
