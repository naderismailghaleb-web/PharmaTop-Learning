
create table public.pt_media_posts(
 id uuid primary key default gen_random_uuid(),
 kind text not null check(kind in ('post','video','reel')),
 title text not null check(char_length(title) between 1 and 200),
 body text not null default '' check(char_length(body)<=20000),
 category text not null default '' check(char_length(category)<=100),
 pinned boolean not null default false,
 status text not null default 'draft' check(status in ('draft','published','archived')),
 published_at timestamptz,
 video_id text,
 updated_at timestamptz not null default now(),
 check((kind='post' and video_id is null) or (kind in ('video','reel') and video_id is not null and video_id ~ '^[A-Za-z0-9_-]{11}$')),
 check(status<>'published' or published_at is not null)
);
create index pt_media_feed_idx on public.pt_media_posts(pinned desc,published_at desc,id desc) where status='published';
create table public.pt_media_images(
 post_id uuid not null references public.pt_media_posts(id) on delete cascade,
 position smallint not null check(position between 0 and 9),
 object_path text not null unique,
 width integer not null check(width between 1 and 4096),
 height integer not null check(height between 1 and 4096),
 primary key(post_id,position),
 check(object_path ~ ('^'||post_id::text||'/[A-Za-z0-9_-]{1,80}\.(jpg|jpeg|png|webp)$'))
);
create table public.pt_media_reactions(
 post_id uuid not null references public.pt_media_posts(id) on delete cascade,
 user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
 liked boolean not null default false,
 saved boolean not null default false,
 primary key(user_id,post_id)
);
create index pt_media_likes_idx on public.pt_media_reactions(post_id) where liked;
alter table public.pt_media_posts enable row level security;
alter table public.pt_media_images enable row level security;
alter table public.pt_media_reactions enable row level security;
revoke all on public.pt_media_posts,public.pt_media_images,public.pt_media_reactions from public,anon,authenticated;
grant select,insert,update,delete on public.pt_media_posts,public.pt_media_images,public.pt_media_reactions to authenticated;
create policy pt_media_admin_posts on public.pt_media_posts for all to authenticated using ((select learning_private.is_admin())) with check ((select learning_private.is_admin()));
create policy pt_media_read_posts on public.pt_media_posts for select to authenticated using(status='published' and published_at<=now() and (select public.learning_get_access()) in ('free','plus'));
create policy pt_media_admin_images on public.pt_media_images for all to authenticated using ((select learning_private.is_admin())) with check ((select learning_private.is_admin()));
create policy pt_media_read_images on public.pt_media_images for select to authenticated using(exists(select 1 from public.pt_media_posts p where p.id=post_id and p.status='published' and p.published_at<=now()));
create policy pt_media_own_reactions on public.pt_media_reactions for all to authenticated using(user_id=(select auth.uid()) and (select public.learning_get_access()) in ('free','plus') and exists(select 1 from public.pt_media_posts p where p.id=post_id and p.status='published' and p.published_at<=now())) with check(user_id=(select auth.uid()) and (select public.learning_get_access()) in ('free','plus') and exists(select 1 from public.pt_media_posts p where p.id=post_id and p.status='published' and p.published_at<=now()));
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types) values('pt-media','pt-media',false,4194304,array['image/jpeg','image/png','image/webp']);
create policy pt_media_storage_admin on storage.objects for all to authenticated using(bucket_id='pt-media' and (select learning_private.is_admin())) with check(bucket_id='pt-media' and (select learning_private.is_admin()));
create policy pt_media_storage_read on storage.objects for select to authenticated using(bucket_id='pt-media' and exists(select 1 from public.pt_media_images i where i.object_path=name));
create function learning_private.pt_media_page_impl_v1(p_limit integer,p_before_pinned boolean,p_before_at timestamptz,p_before_id uuid) returns jsonb
language plpgsql stable security definer set search_path='' as $$
declare u uuid:=auth.uid(); result jsonb;
begin
 if u is null or coalesce(public.learning_get_access(),'') not in ('free','plus') then raise exception 'Not authorized' using errcode='42501'; end if;
 if p_limit is null or p_limit not between 1 and 30 then raise exception 'Invalid page size' using errcode='22023'; end if;
 if (p_before_id is null and (p_before_at is not null or p_before_pinned is not null)) or (p_before_id is not null and (p_before_at is null or p_before_pinned is null)) then raise exception 'Invalid cursor' using errcode='22023'; end if;
 select coalesce(jsonb_agg(row_data order by pinned desc,published_at desc,id desc),'[]'::jsonb) into result from (
 select p.pinned,p.published_at,p.id,jsonb_build_object('id',p.id,'kind',p.kind,'title',p.title,'body',p.body,'category',p.category,'pinned',p.pinned,'published_at',p.published_at,'updated_at',p.updated_at,'video_id',p.video_id,
 'images',coalesce((select jsonb_agg(jsonb_build_object('path',i.object_path,'width',i.width,'height',i.height,'position',i.position) order by i.position) from public.pt_media_images i where i.post_id=p.id),'[]'::jsonb),
 'likes',(select count(*) from public.pt_media_reactions r where r.post_id=p.id and r.liked),
 'liked',coalesce((select r.liked from public.pt_media_reactions r where r.post_id=p.id and r.user_id=u),false),
 'saved',coalesce((select r.saved from public.pt_media_reactions r where r.post_id=p.id and r.user_id=u),false)) row_data
 from public.pt_media_posts p where p.status='published' and p.published_at<=now()
 and (p_before_id is null or (p.pinned,p.published_at,p.id)<(p_before_pinned,p_before_at,p_before_id))
 order by p.pinned desc,p.published_at desc,p.id desc limit p_limit) s;
 return result;
end $$;
revoke all on function learning_private.pt_media_page_impl_v1(integer,boolean,timestamptz,uuid) from public,anon,authenticated;
grant execute on function learning_private.pt_media_page_impl_v1(integer,boolean,timestamptz,uuid) to authenticated;
create function public.pt_media_page_v1(p_limit integer default 15,p_before_pinned boolean default null,p_before_at timestamptz default null,p_before_id uuid default null) returns jsonb
language sql stable security invoker set search_path='' as $$ select learning_private.pt_media_page_impl_v1(p_limit,p_before_pinned,p_before_at,p_before_id) $$;
revoke all on function public.pt_media_page_v1(integer,boolean,timestamptz,uuid) from public,anon,authenticated;
grant execute on function public.pt_media_page_v1(integer,boolean,timestamptz,uuid) to authenticated;
create function learning_private.pt_set_display_name_impl_v1(p_name text) returns text language plpgsql security definer set search_path='' as $$
declare v_name text:=btrim(p_name); v_saved text;
begin
 if auth.uid() is null or coalesce(public.learning_get_access(),'') not in ('free','plus') then raise exception 'Not authorized' using errcode='42501'; end if;
 if v_name is null or char_length(v_name) not between 2 and 60 or v_name ~ '[[:cntrl:]]' then raise exception 'Invalid display name' using errcode='22023'; end if;
 update public.learning_profiles set display_name=v_name,updated_at=now() where user_id=auth.uid() returning display_name into v_saved;
 if v_saved is null then raise exception 'Profile missing'; end if;
 return v_saved;
end $$;
revoke all on function learning_private.pt_set_display_name_impl_v1(text) from public,anon,authenticated;
grant execute on function learning_private.pt_set_display_name_impl_v1(text) to authenticated;
create function public.pt_set_display_name_v1(p_name text) returns text language sql security invoker set search_path='' as $$ select learning_private.pt_set_display_name_impl_v1(p_name) $$;
revoke all on function public.pt_set_display_name_v1(text) from public,anon,authenticated;
grant execute on function public.pt_set_display_name_v1(text) to authenticated;
create table public.pt_avatars(
 user_id uuid primary key references public.learning_profiles(user_id) on delete cascade,
 object_path text not null unique,
 updated_at timestamptz not null default now(),
 check(object_path ~ ('^'||user_id::text||'/[A-Za-z0-9_-]{1,80}\.(jpg|jpeg|png|webp)$'))
);
alter table public.pt_avatars enable row level security;
revoke all on public.pt_avatars from public,anon,authenticated;
grant select,insert,update,delete on public.pt_avatars to authenticated;
create policy pt_avatar_self on public.pt_avatars for all to authenticated using(user_id=(select auth.uid()) and (select public.learning_get_access()) in ('free','plus')) with check(user_id=(select auth.uid()) and (select public.learning_get_access()) in ('free','plus'));
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types) values('pt-avatars','pt-avatars',false,524288,array['image/jpeg','image/png','image/webp']);
create policy pt_avatar_storage_owner on storage.objects for all to authenticated using(bucket_id='pt-avatars' and split_part(name,'/',1)=(select auth.uid())::text and (select public.learning_get_access()) in ('free','plus')) with check(bucket_id='pt-avatars' and split_part(name,'/',1)=(select auth.uid())::text and (select public.learning_get_access()) in ('free','plus'));

