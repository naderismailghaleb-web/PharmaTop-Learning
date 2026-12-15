
create table public.pt_rx_cases(
 id uuid primary key default gen_random_uuid(),
 title text not null check(char_length(title) between 1 and 200),
 difficulty text not null default 'medium' check(difficulty in ('easy','medium','hard')),
 image_path text not null unique,
 options text[] not null check(cardinality(options) between 2 and 20),
 revision integer not null default 1 check(revision>=1),
 status text not null default 'draft' check(status in ('draft','published','archived')),
 published_at timestamptz,
 reviewed_at timestamptz,
 updated_at timestamptz not null default now(),
 check(image_path ~ ('^'||id::text||'/[A-Za-z0-9_-]{1,80}\.(jpg|jpeg|png|webp)$')),
 check(status<>'published' or (published_at is not null and reviewed_at is not null))
);
create table learning_private.pt_rx_keys(
 case_id uuid primary key references public.pt_rx_cases(id) on delete cascade,
 correct_options integer[] not null check(cardinality(correct_options) between 1 and 20),
 explanation text not null default '' check(char_length(explanation)<=10000),
 reviewed_by uuid references auth.users(id) on delete set null
);
create table public.pt_rx_attempts(
 user_id uuid not null references public.learning_profiles(user_id) on delete cascade,
 event_id uuid not null,
 case_id uuid not null references public.pt_rx_cases(id),
 revision integer not null,
 selected_options integer[] not null,
 correct boolean not null,
 submitted_at timestamptz not null default now(),
 primary key(user_id,event_id)
);
create index pt_rx_attempts_case_idx on public.pt_rx_attempts(case_id);
alter table public.pt_rx_cases enable row level security;
alter table learning_private.pt_rx_keys enable row level security;
alter table public.pt_rx_attempts enable row level security;
revoke all on public.pt_rx_cases,learning_private.pt_rx_keys,public.pt_rx_attempts from public,anon,authenticated;
grant select on public.pt_rx_cases,public.pt_rx_attempts to authenticated;
create policy pt_rx_admin_read on public.pt_rx_cases for select to authenticated using((select learning_private.is_admin()));
create policy pt_rx_plus_read on public.pt_rx_cases for select to authenticated using(status='published' and published_at<=now() and reviewed_at is not null and (select public.learning_get_access())='plus');
create policy pt_rx_attempts_read on public.pt_rx_attempts for select to authenticated using(user_id=(select auth.uid()) or (select learning_private.is_admin()));
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types) values('pt-rx','pt-rx',false,4194304,array['image/jpeg','image/png','image/webp']);
create policy pt_rx_storage_admin on storage.objects for all to authenticated using(bucket_id='pt-rx' and (select learning_private.is_admin())) with check(bucket_id='pt-rx' and (select learning_private.is_admin()));
create policy pt_rx_storage_read on storage.objects for select to authenticated using(bucket_id='pt-rx' and exists(select 1 from public.pt_rx_cases r where r.image_path=name));
create function learning_private.pt_rx_save_impl_v1(p_id uuid,p_title text,p_difficulty text,p_image_path text,p_options text[],p_correct integer[],p_explanation text,p_status text,p_publish_at timestamptz,p_reviewed boolean) returns uuid
language plpgsql security definer set search_path='' as $$
declare c public.pt_rx_cases%rowtype; v_correct integer[]; v_now timestamptz:=now();
begin
 if auth.uid() is null or not learning_private.is_admin() then raise exception 'ADMIN_REQUIRED' using errcode='42501'; end if;
 if p_id is null or p_status is null or p_status not in ('draft','published','archived') or p_options is null or array_ndims(p_options)<>1 or array_lower(p_options,1)<>1 or cardinality(p_options) not between 2 and 20 or exists(select 1 from unnest(p_options) x where x is null or char_length(btrim(x)) not between 1 and 500) or (select count(distinct lower(btrim(x))) from unnest(p_options) x)<>cardinality(p_options) then raise exception 'INVALID_CASE' using errcode='22023'; end if;
 if p_correct is null or array_ndims(p_correct)<>1 or cardinality(p_correct) not between 1 and cardinality(p_options) or exists(select 1 from unnest(p_correct) x where x is null or x<0 or x>=cardinality(p_options)) or (select count(distinct x) from unnest(p_correct) x)<>cardinality(p_correct) then raise exception 'INVALID_CORRECT_OPTIONS' using errcode='22023'; end if;
 if p_status='published' and (p_reviewed is distinct from true or p_publish_at is null or not exists(select 1 from storage.objects where bucket_id='pt-rx' and name=p_image_path)) then raise exception 'REVIEW_AND_IMAGE_REQUIRED' using errcode='22023'; end if;
 select array_agg(x order by x) into v_correct from unnest(p_correct) x;
 select * into c from public.pt_rx_cases where id=p_id for update;
 if found then
  update public.pt_rx_cases set title=btrim(p_title),difficulty=p_difficulty,image_path=p_image_path,options=p_options,revision=revision+1,status=p_status,published_at=p_publish_at,reviewed_at=case when p_reviewed is true then v_now end,updated_at=v_now where id=p_id;
 else
  insert into public.pt_rx_cases(id,title,difficulty,image_path,options,status,published_at,reviewed_at) values(p_id,btrim(p_title),p_difficulty,p_image_path,p_options,p_status,p_publish_at,case when p_reviewed is true then v_now end);
 end if;
 insert into learning_private.pt_rx_keys(case_id,correct_options,explanation,reviewed_by) values(p_id,v_correct,coalesce(p_explanation,''),case when p_reviewed is true then auth.uid() end)
 on conflict(case_id) do update set correct_options=excluded.correct_options,explanation=excluded.explanation,reviewed_by=excluded.reviewed_by;
 return p_id;
end $$;
create function public.pt_rx_save_v1(p_id uuid,p_title text,p_difficulty text,p_image_path text,p_options text[],p_correct integer[],p_explanation text,p_status text,p_publish_at timestamptz,p_reviewed boolean) returns uuid
language sql security invoker set search_path='' as $$ select learning_private.pt_rx_save_impl_v1(p_id,p_title,p_difficulty,p_image_path,p_options,p_correct,p_explanation,p_status,p_publish_at,p_reviewed) $$;
revoke all on function learning_private.pt_rx_save_impl_v1(uuid,text,text,text,text[],integer[],text,text,timestamptz,boolean),public.pt_rx_save_v1(uuid,text,text,text,text[],integer[],text,text,timestamptz,boolean) from public,anon,authenticated;
grant execute on function learning_private.pt_rx_save_impl_v1(uuid,text,text,text,text[],integer[],text,text,timestamptz,boolean),public.pt_rx_save_v1(uuid,text,text,text,text[],integer[],text,text,timestamptz,boolean) to authenticated;
create function learning_private.pt_rx_get_admin_impl_v1(p_id uuid) returns jsonb language plpgsql stable security definer set search_path='' as $$
begin
 if auth.uid() is null or not learning_private.is_admin() then raise exception 'ADMIN_REQUIRED' using errcode='42501'; end if;
 return (select to_jsonb(c)||jsonb_build_object('correct_options',k.correct_options,'explanation',k.explanation) from public.pt_rx_cases c join learning_private.pt_rx_keys k on k.case_id=c.id where c.id=p_id);
end $$;
create function public.pt_rx_get_admin_v1(p_id uuid) returns jsonb language sql stable security invoker set search_path='' as $$ select learning_private.pt_rx_get_admin_impl_v1(p_id) $$;
revoke all on function learning_private.pt_rx_get_admin_impl_v1(uuid),public.pt_rx_get_admin_v1(uuid) from public,anon,authenticated;
grant execute on function learning_private.pt_rx_get_admin_impl_v1(uuid),public.pt_rx_get_admin_v1(uuid) to authenticated;
create function learning_private.pt_rx_submit_impl_v1(p_id uuid,p_revision integer,p_event_id uuid,p_selected integer[]) returns jsonb language plpgsql security definer set search_path='' as $$
declare u uuid:=auth.uid(); c public.pt_rx_cases%rowtype; k learning_private.pt_rx_keys%rowtype; a public.pt_rx_attempts%rowtype; v_selected integer[]; v_correct boolean;
begin
 if u is null then raise exception 'PLUS_REQUIRED' using errcode='42501'; end if;
 perform 1 from public.learning_profiles where user_id=u for update;
 if public.learning_get_access() is distinct from 'plus' then raise exception 'PLUS_REQUIRED' using errcode='42501'; end if;
 if p_event_id is null or p_revision is null or p_selected is null or array_ndims(p_selected)<>1 or cardinality(p_selected) not between 1 and 20 or exists(select 1 from unnest(p_selected) x where x is null or x<0) or (select count(distinct x) from unnest(p_selected) x)<>cardinality(p_selected) then raise exception 'INVALID_SELECTION' using errcode='22023'; end if;
 select array_agg(x order by x) into v_selected from unnest(p_selected) x;
 select * into a from public.pt_rx_attempts where user_id=u and event_id=p_event_id;
 if found then
  if a.case_id is distinct from p_id or a.revision is distinct from p_revision or a.selected_options is distinct from v_selected then raise exception 'EVENT_ID_CONFLICT'; end if;
  return jsonb_build_object('correct',a.correct,'duplicate',true,'xp_awarded',0);
 end if;
 select * into c from public.pt_rx_cases where id=p_id and status='published' and published_at<=now() and reviewed_at is not null for share;
 if not found or c.revision<>p_revision then raise exception 'CASE_UNAVAILABLE'; end if;
 if exists(select 1 from unnest(v_selected) x where x>=cardinality(c.options)) then raise exception 'INVALID_SELECTION'; end if;
 select * into strict k from learning_private.pt_rx_keys where case_id=p_id;
 v_correct:=k.correct_options=v_selected;
 insert into public.pt_rx_attempts(user_id,event_id,case_id,revision,selected_options,correct) values(u,p_event_id,p_id,p_revision,v_selected,v_correct);
 return jsonb_build_object('correct',v_correct,'duplicate',false,'correct_options',k.correct_options,'explanation',k.explanation,'xp_awarded',0);
end $$;
create function public.pt_rx_submit_v1(p_id uuid,p_revision integer,p_event_id uuid,p_selected integer[]) returns jsonb language sql security invoker set search_path='' as $$ select learning_private.pt_rx_submit_impl_v1(p_id,p_revision,p_event_id,p_selected) $$;
revoke all on function learning_private.pt_rx_submit_impl_v1(uuid,integer,uuid,integer[]),public.pt_rx_submit_v1(uuid,integer,uuid,integer[]) from public,anon,authenticated;
grant execute on function learning_private.pt_rx_submit_impl_v1(uuid,integer,uuid,integer[]),public.pt_rx_submit_v1(uuid,integer,uuid,integer[]) to authenticated;

create table public.pt_books(
 id text primary key check(id ~ '^[a-z0-9_-]{1,100}$'),
 title text not null check(char_length(title) between 1 and 200),
 description text not null default '',
 file_path text not null unique,
 active boolean not null default false,
 updated_at timestamptz not null default now(),
 check(file_path ~ ('^'||id||'/[A-Za-z0-9_-]{1,80}\.pdf$'))
);
create table public.pt_book_entitlements(
 book_id text not null references public.pt_books(id) on delete restrict,
 user_id uuid not null references public.learning_profiles(user_id) on delete cascade,
 active boolean not null default true,
 expires_at timestamptz,
 granted_at timestamptz not null default now(),
 primary key(user_id,book_id)
);
alter table public.pt_books enable row level security;
alter table public.pt_book_entitlements enable row level security;
revoke all on public.pt_books,public.pt_book_entitlements from public,anon,authenticated;
grant select,insert,update,delete on public.pt_books,public.pt_book_entitlements to authenticated;
create policy pt_book_admin on public.pt_books for all to authenticated using((select learning_private.is_admin())) with check((select learning_private.is_admin()));
create policy pt_book_catalog on public.pt_books for select to authenticated using(active and (select public.learning_get_access()) in ('free','plus'));
create policy pt_book_grant_admin on public.pt_book_entitlements for all to authenticated using((select learning_private.is_admin())) with check((select learning_private.is_admin()));
create policy pt_book_grant_own on public.pt_book_entitlements for select to authenticated using(user_id=(select auth.uid()) and (select public.learning_get_access()) in ('free','plus'));
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types) values('pt-books','pt-books',false,52428800,array['application/pdf']);
create policy pt_books_storage_admin on storage.objects for all to authenticated using(bucket_id='pt-books' and (select learning_private.is_admin())) with check(bucket_id='pt-books' and (select learning_private.is_admin()));
create policy pt_books_storage_read on storage.objects for select to authenticated using(bucket_id='pt-books' and exists(select 1 from public.pt_books b join public.pt_book_entitlements e on e.book_id=b.id where b.file_path=name and b.active and e.user_id=(select auth.uid()) and e.active and (e.expires_at is null or e.expires_at>now())));

