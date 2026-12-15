create function learning_private.pt_admin_live_v2() returns boolean language sql stable security definer set search_path='' as $$select learning_private.is_admin() and exists(select 1 from auth.sessions s where s.user_id=auth.uid() and s.id::text=auth.jwt()->>'session_id' and (s.not_after is null or s.not_after>now()))$$;
revoke all on function learning_private.pt_admin_live_v2() from public,anon,authenticated;
grant execute on function learning_private.pt_admin_live_v2() to authenticated;
create function public.pt_admin_live_v2() returns boolean language sql stable security invoker set search_path='' as $$select learning_private.pt_admin_live_v2()$$;
revoke all on function public.pt_admin_live_v2() from public,anon,authenticated;
grant execute on function public.pt_admin_live_v2() to authenticated;
create function learning_private.pt_rx_archive_impl_v2(p_id uuid,p_revision integer) returns boolean language plpgsql security definer set search_path='' as $$begin
if not learning_private.pt_admin_live_v2() then raise exception 'ADMIN_REQUIRED' using errcode='42501';end if;
update public.pt_rx_cases set status='archived',revision=revision+1,updated_at=now() where id=p_id and revision=p_revision;
if not found then raise exception 'CASE_CHANGED_OR_MISSING';end if;return true;end$$;
create function public.pt_rx_archive_v2(p_id uuid,p_revision integer) returns boolean language sql security invoker set search_path='' as $$select learning_private.pt_rx_archive_impl_v2(p_id,p_revision)$$;
revoke all on function learning_private.pt_rx_archive_impl_v2(uuid,integer),public.pt_rx_archive_v2(uuid,integer) from public,anon,authenticated;
grant execute on function learning_private.pt_rx_archive_impl_v2(uuid,integer),public.pt_rx_archive_v2(uuid,integer) to authenticated;
create table learning_private.admin_account_audit_v2(id uuid primary key default gen_random_uuid(),actor_id uuid not null,target_id uuid not null,action text not null check(action in ('create_student','reset_password')),created_at timestamptz not null default now());
alter table learning_private.admin_account_audit_v2 enable row level security;
revoke all on learning_private.admin_account_audit_v2 from public,anon,authenticated;
create function public.pt_admin_audit_v2(p_actor uuid,p_target uuid,p_action text) returns void language sql security definer set search_path='' as $$insert into learning_private.admin_account_audit_v2(actor_id,target_id,action) values(p_actor,p_target,p_action)$$;
revoke all on function public.pt_admin_audit_v2(uuid,uuid,text) from public,anon,authenticated;
grant execute on function public.pt_admin_audit_v2(uuid,uuid,text) to service_role;
create function public.pt_admin_target_is_admin_v2(p_target uuid) returns boolean language sql stable security definer set search_path='' as $$select exists(select 1 from public.learning_admins where user_id=p_target)$$;
revoke all on function public.pt_admin_target_is_admin_v2(uuid) from public,anon,authenticated;
grant execute on function public.pt_admin_target_is_admin_v2(uuid) to service_role;

