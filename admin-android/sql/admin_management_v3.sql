-- Administrative student directory; never expose auth.users to client roles.
create or replace function learning_private.pt_admin_students_impl_v3(p_search text, p_offset integer)
returns table(user_id uuid, display_name text, phone text, email text, status text, created_at timestamptz)
language plpgsql stable security definer set search_path = '' as $$
begin
 if not coalesce(learning_private.pt_admin_live_v2(), false) then raise exception 'Admin session required' using errcode='42501'; end if;
 return query select p.user_id,p.display_name,p.phone,u.email::text,p.status,p.created_at
 from public.learning_profiles p join auth.users u on u.id=p.user_id
 where not exists(select 1 from public.learning_admins a where a.user_id=p.user_id)
 and (coalesce(btrim(p_search),'')='' or strpos(lower(p.display_name),lower(btrim(p_search)))>0 or strpos(lower(coalesce(u.email,'')),lower(btrim(p_search)))>0 or strpos(coalesce(p.phone,''),btrim(p_search))>0 or p.user_id::text=btrim(p_search))
 order by p.created_at desc,p.user_id limit 50 offset greatest(coalesce(p_offset,0),0);
end; $$;
create or replace function public.pt_admin_students_v3(p_search text default '',p_offset integer default 0)
returns table(user_id uuid,display_name text,phone text,email text,status text,created_at timestamptz)
language sql stable security invoker set search_path='' as $$ select * from learning_private.pt_admin_students_impl_v3(p_search,p_offset) $$;
create or replace function learning_private.pt_admin_student_edit_impl_v3(p_user_id uuid,p_display_name text,p_phone text,p_status text)
returns boolean language plpgsql security definer set search_path='' as $$
begin
 if not coalesce(learning_private.pt_admin_live_v2(),false) then raise exception 'Admin session required' using errcode='42501'; end if;
 if exists(select 1 from public.learning_admins a where a.user_id=p_user_id) then raise exception 'Cannot edit an administrator' using errcode='42501'; end if;
 if p_display_name is null or length(btrim(p_display_name)) not between 1 and 150 or length(coalesce(p_phone,''))>50 or p_status is null or p_status not in ('enabled','blocked') then raise exception 'Invalid student data' using errcode='22023'; end if;
 update public.learning_profiles p set display_name=btrim(p_display_name),phone=nullif(btrim(p_phone),''),status=p_status,updated_at=now() where p.user_id=p_user_id;
 return found;
end; $$;
create or replace function public.pt_admin_student_edit_v3(p_user_id uuid,p_display_name text,p_phone text,p_status text)
returns boolean language sql security invoker set search_path='' as $$ select learning_private.pt_admin_student_edit_impl_v3(p_user_id,p_display_name,p_phone,p_status) $$;
revoke all on function learning_private.pt_admin_students_impl_v3(text,integer),public.pt_admin_students_v3(text,integer),learning_private.pt_admin_student_edit_impl_v3(uuid,text,text,text),public.pt_admin_student_edit_v3(uuid,text,text,text) from public,anon,authenticated;
grant execute on function learning_private.pt_admin_students_impl_v3(text,integer),public.pt_admin_students_v3(text,integer),learning_private.pt_admin_student_edit_impl_v3(uuid,text,text,text),public.pt_admin_student_edit_v3(uuid,text,text,text) to authenticated;

alter table public.pt_media_posts add column if not exists deleted_at timestamptz;
alter table public.pt_books add column if not exists deleted_at timestamptz;
alter table public.app_notifications add column if not exists deleted_at timestamptz;
alter table public.pt_media_posts add constraint pt_media_deleted_hidden_v3 check(deleted_at is null or status='archived');
alter table public.pt_books add constraint pt_book_deleted_hidden_v3 check(deleted_at is null or not active);
alter table public.app_notifications add constraint pt_notification_deleted_hidden_v3 check(deleted_at is null or (published_at is null and scheduled_at is null));
grant select(deleted_at),update(deleted_at) on public.pt_media_posts,public.pt_books,public.app_notifications to authenticated;
notify pgrst,'reload schema';