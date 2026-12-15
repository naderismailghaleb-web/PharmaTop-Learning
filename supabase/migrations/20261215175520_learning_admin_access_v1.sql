create function learning_private.pt_admin_membership_v1() returns boolean language sql stable security definer set search_path='' as $$select auth.uid() is not null and exists(select 1 from public.learning_admins where user_id=auth.uid())$$;
revoke all on function learning_private.pt_admin_membership_v1() from public,anon,authenticated;
grant execute on function learning_private.pt_admin_membership_v1() to authenticated;
create function public.pt_admin_status_v1() returns jsonb language sql stable security invoker set search_path='' as $$select jsonb_build_object('member',learning_private.pt_admin_membership_v1(),'authorized',learning_private.is_admin())$$;
revoke all on function public.pt_admin_status_v1() from public,anon,authenticated;
grant execute on function public.pt_admin_status_v1() to authenticated;
grant update(status) on public.learning_profiles to authenticated;
