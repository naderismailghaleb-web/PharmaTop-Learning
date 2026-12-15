
create function learning_private.pt_rx_save_checked_impl_v2(p_id uuid,p_expected_revision integer,p_title text,p_difficulty text,p_image_path text,p_options text[],p_correct integer[],p_explanation text,p_status text,p_publish_at timestamptz,p_reviewed boolean) returns uuid language plpgsql security definer set search_path='' as $$
declare v_revision integer;
begin
 if not learning_private.pt_admin_live_v2() then raise exception 'ADMIN_REQUIRED' using errcode='42501';end if;
 select revision into v_revision from public.pt_rx_cases where id=p_id for update;
 if (found and (p_expected_revision is null or p_expected_revision<>v_revision)) or (not found and p_expected_revision is not null) then raise exception 'CASE_CHANGED_OR_MISSING';end if;
 return learning_private.pt_rx_save_impl_v1(p_id,p_title,p_difficulty,p_image_path,p_options,p_correct,p_explanation,p_status,p_publish_at,p_reviewed);
end $$;
create function public.pt_rx_save_checked_v2(p_id uuid,p_expected_revision integer,p_title text,p_difficulty text,p_image_path text,p_options text[],p_correct integer[],p_explanation text,p_status text,p_publish_at timestamptz,p_reviewed boolean) returns uuid language sql security invoker set search_path='' as $$select learning_private.pt_rx_save_checked_impl_v2(p_id,p_expected_revision,p_title,p_difficulty,p_image_path,p_options,p_correct,p_explanation,p_status,p_publish_at,p_reviewed)$$;
revoke all on function learning_private.pt_rx_save_checked_impl_v2(uuid,integer,text,text,text,text[],integer[],text,text,timestamptz,boolean),public.pt_rx_save_checked_v2(uuid,integer,text,text,text,text[],integer[],text,text,timestamptz,boolean) from public,anon,authenticated;
grant execute on function learning_private.pt_rx_save_checked_impl_v2(uuid,integer,text,text,text,text[],integer[],text,text,timestamptz,boolean),public.pt_rx_save_checked_v2(uuid,integer,text,text,text,text[],integer[],text,text,timestamptz,boolean) to authenticated;
create table public.pt_notification_push_v2(notification_id uuid primary key references public.app_notifications(id) on delete restrict,status text not null check(status in ('sending','sent','failed','unknown')),claimed_at timestamptz not null default now(),finished_at timestamptz,provider_id text);
alter table public.pt_notification_push_v2 enable row level security;
revoke all on public.pt_notification_push_v2 from public,anon,authenticated;
grant select,insert,update on public.pt_notification_push_v2 to service_role;
grant select on public.pt_notification_push_v2 to authenticated;
create policy pt_push_admin_read_v2 on public.pt_notification_push_v2 for select to authenticated using((select learning_private.pt_admin_live_v2()));

