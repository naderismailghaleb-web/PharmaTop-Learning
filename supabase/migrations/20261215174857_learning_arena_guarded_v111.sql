
create table learning_private.arena_gate_v1(singleton boolean primary key check(singleton),enabled boolean not null default false);
insert into learning_private.arena_gate_v1 values(true,false);
create table learning_private.arena_members_v1(user_id uuid primary key references auth.users(id) on delete cascade,opted_in boolean not null default true,league integer not null default 1 check(league between 1 and 10));
create table learning_private.arena_entries_v1(week_start timestamptz not null,user_id uuid not null references learning_private.arena_members_v1(user_id) on delete cascade,league integer not null check(league between 1 and 10),cohort integer not null check(cohort>0),joined_at timestamptz not null default now(),final_rank integer,final_xp bigint,next_league integer check(next_league between 1 and 10),primary key(week_start,user_id));
create index arena_cohort_v1 on learning_private.arena_entries_v1(week_start,league,cohort);
create index if not exists arena_xp_date_v1 on public.learning_xp_events(user_id,earned_at);
alter table learning_private.arena_gate_v1 enable row level security;
alter table learning_private.arena_members_v1 enable row level security;
alter table learning_private.arena_entries_v1 enable row level security;
revoke all on learning_private.arena_gate_v1,learning_private.arena_members_v1,learning_private.arena_entries_v1 from public,anon,authenticated;
create function learning_private.arena_week_v1() returns timestamptz language sql stable set search_path='' as $$select date_trunc('week',now() at time zone 'Asia/Aden') at time zone 'Asia/Aden'$$;
create function learning_private.arena_scores_v1(w timestamptz,l integer,c integer) returns table(user_id uuid,xp bigint,rnk bigint,n bigint) language sql stable security definer set search_path='' as $$
with scores as (select e.user_id,e.joined_at,coalesce((select sum(x.xp)::bigint from public.learning_xp_events x where x.user_id=e.user_id and x.earned_at>=w and x.earned_at<w+interval '168 hours'),0)::bigint as xp from learning_private.arena_entries_v1 e join learning_private.arena_members_v1 m on m.user_id=e.user_id join public.learning_profiles p on p.user_id=e.user_id where e.week_start=w and e.league=l and e.cohort=c and m.opted_in and p.status='enabled')
select user_id,xp,row_number() over(order by xp desc,joined_at,user_id),count(*) over() from scores $$;
create function learning_private.arena_avatar_v1(raw jsonb) returns jsonb language sql immutable set search_path='' as $$
select coalesce(jsonb_object_agg(f.k,case when jsonb_typeof(raw->f.k)='number' and (raw->>f.k) ~ '^[0-9]$' then case when (raw->>f.k)::integer between 0 and f.mx then raw->f.k else to_jsonb(f.def) end else to_jsonb(f.def) end),'{}'::jsonb) from (values ('face',2,0),('skin',5,2),('hair',6,1),('hairColor',4,0),('cover',2,0),('coverColor',5,0),('glasses',2,0),('beard',3,0),('expression',2,0),('outfit',3,0),('background',4,0)) f(k,mx,def) $$;
create function learning_private.arena_public_stats_v1(u uuid) returns jsonb language sql stable security definer set search_path='' as $$
with days as (select d.activity_date as activity_day from public.learning_activity_days d where d.user_id=u union select (h.recorded_at at time zone 'Asia/Aden')::date from learning_private.heart_answer_events h where h.user_id=u), totals as(select coalesce(sum(xp),0)::bigint as xp from public.learning_xp_events where user_id=u)
select jsonb_build_object('active_days',(select count(*) from days where activity_day<=(now() at time zone 'Asia/Aden')::date),'total_xp',t.xp,'level',1+t.xp/250) from totals t $$;
create function learning_private.arena_finalize_v1() returns integer language plpgsql security definer set search_path='' as $$
declare g record; closed integer:=0;
begin
 perform pg_advisory_xact_lock(829741);
 for g in select distinct week_start,league,cohort from learning_private.arena_entries_v1 where week_start<learning_private.arena_week_v1() and final_rank is null order by week_start,league,cohort loop
 with s as(select * from learning_private.arena_scores_v1(g.week_start,g.league,g.cohort))
 update learning_private.arena_entries_v1 e set final_rank=s.rnk::int,final_xp=s.xp,next_league=case when s.n=30 and s.rnk<=10 then least(10,g.league+1) when s.n=30 and s.rnk>=26 then greatest(1,g.league-1) else g.league end from s where e.week_start=g.week_start and e.user_id=s.user_id and e.final_rank is null;
 update learning_private.arena_entries_v1 set final_rank=0,final_xp=0,next_league=league where week_start=g.week_start and league=g.league and cohort=g.cohort and final_rank is null;
 update learning_private.arena_members_v1 m set league=e.next_league from learning_private.arena_entries_v1 e where e.week_start=g.week_start and e.league=g.league and e.cohort=g.cohort and m.user_id=e.user_id;
 closed:=closed+1;
 end loop; return closed;
end $$;
create function learning_private.arena_board_impl_v1() returns jsonb language plpgsql security definer set search_path='' as $$
declare u uuid:=auth.uid();w timestamptz:=learning_private.arena_week_v1();e learning_private.arena_entries_v1%rowtype;rows jsonb;
begin
 if u is null or not exists(select 1 from public.learning_profiles p where p.user_id=u and p.status='enabled') then raise exception 'ACCESS_DENIED' using errcode='42501';end if;
 if not exists(select 1 from learning_private.arena_gate_v1 where singleton and enabled) then return jsonb_build_object('status','disabled');end if;
 if not exists(select 1 from learning_private.arena_members_v1 m where m.user_id=u and m.opted_in) then return jsonb_build_object('status','not_joined');end if;
 select * into e from learning_private.arena_entries_v1 a where a.week_start=w and a.user_id=u;
 if not found then return jsonb_build_object('status','waiting');end if;
 select coalesce(jsonb_agg(jsonb_build_object('rank',s.rnk,'own',s.user_id=u,'name',left(coalesce(nullif(btrim(p.display_name),''),'منافس'),100),'xp',s.xp,'avatar',learning_private.arena_avatar_v1(a.raw_user_meta_data->'pt_avatar_v1'),'stats',learning_private.arena_public_stats_v1(s.user_id)) order by s.rnk),'[]'::jsonb) into rows from learning_private.arena_scores_v1(w,e.league,e.cohort) s join public.learning_profiles p on p.user_id=s.user_id join auth.users a on a.id=s.user_id;
 return jsonb_build_object('status','joined','league',e.league,'starts',w,'ends',w+interval '168 hours','rows',rows);
end $$;
create function learning_private.arena_join_impl_v1() returns jsonb language plpgsql security definer set search_path='' as $$
declare u uuid:=auth.uid();w timestamptz:=learning_private.arena_week_v1();l integer;c integer;
begin
 if u is null or not exists(select 1 from public.learning_profiles p where p.user_id=u and p.status='enabled') then raise exception 'ACCESS_DENIED' using errcode='42501';end if;
 if not exists(select 1 from learning_private.arena_gate_v1 where singleton and enabled) then return jsonb_build_object('status','disabled');end if;
 perform pg_advisory_xact_lock(829741);perform learning_private.arena_finalize_v1();
 insert into learning_private.arena_members_v1(user_id,opted_in) values(u,true) on conflict(user_id) do update set opted_in=true;
 if not exists(select 1 from learning_private.arena_entries_v1 where user_id=u and week_start=w) then
 select league into l from learning_private.arena_members_v1 where user_id=u;
 select coalesce(max(cohort),1) into c from learning_private.arena_entries_v1 where week_start=w and league=l;
 if (select count(*) from learning_private.arena_entries_v1 where week_start=w and league=l and cohort=c)>=30 then c:=c+1;end if;
 insert into learning_private.arena_entries_v1(week_start,user_id,league,cohort) values(w,u,l,c);
 end if;
 return learning_private.arena_board_impl_v1();
end $$;
create function learning_private.arena_leave_impl_v1() returns jsonb language plpgsql security definer set search_path='' as $$
begin if auth.uid() is null then raise exception 'ACCESS_DENIED' using errcode='42501';end if;perform pg_advisory_xact_lock(829741);update learning_private.arena_members_v1 set opted_in=false where user_id=auth.uid();return jsonb_build_object('status','not_joined');end $$;
create function public.learning_arena_board_v1() returns jsonb language sql security invoker set search_path='' as $$select learning_private.arena_board_impl_v1()$$;
create function public.learning_arena_join_v1() returns jsonb language sql security invoker set search_path='' as $$select learning_private.arena_join_impl_v1()$$;
create function public.learning_arena_leave_v1() returns jsonb language sql security invoker set search_path='' as $$select learning_private.arena_leave_impl_v1()$$;
revoke all on function learning_private.arena_week_v1(),learning_private.arena_scores_v1(timestamptz,integer,integer),learning_private.arena_finalize_v1(),learning_private.arena_avatar_v1(jsonb),learning_private.arena_public_stats_v1(uuid),learning_private.arena_board_impl_v1(),learning_private.arena_join_impl_v1(),learning_private.arena_leave_impl_v1(),public.learning_arena_board_v1(),public.learning_arena_join_v1(),public.learning_arena_leave_v1() from public,anon,authenticated;
grant execute on function learning_private.arena_board_impl_v1(),learning_private.arena_join_impl_v1(),learning_private.arena_leave_impl_v1(),public.learning_arena_board_v1(),public.learning_arena_join_v1(),public.learning_arena_leave_v1() to authenticated;

