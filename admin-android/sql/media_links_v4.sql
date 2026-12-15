alter table public.pt_media_posts add constraint pt_media_provider_link_v4 check ((kind='post' and video_id is null) or (kind in ('video','reel') and video_id is not null and char_length(video_id)<=160 and (video_id ~ '^[A-Za-z0-9_-]{11}$' or video_id ~ '^https://www[.]facebook[.]com/(reel|videos)/[0-9]{5,25}/$' or video_id ~ '^https://www[.]instagram[.]com/reel/[A-Za-z0-9_-]{5,30}/$')));
alter table public.pt_media_posts drop constraint pt_media_posts_check;
do $test$ declare n int; begin
 begin
  insert into public.pt_media_posts(kind,title,video_id) values ('reel','Rollback check','qNJogI-P0T0'),('reel','Rollback check','https://www.facebook.com/reel/123456789012345/'),('reel','Rollback check','https://www.instagram.com/reel/AbCdEf12345/'),('video','Rollback check','https://www.facebook.com/videos/123456789012345/'),('post','Rollback check',null);
  begin
   insert into public.pt_media_posts(kind,title,video_id) values('reel','Rollback check','https://www.facebook.com.evil.test/reel/12345/');
   raise exception 'INVALID_HOST_WAS_ACCEPTED';
  exception when check_violation then null; end;
  begin
   insert into public.pt_media_posts(kind,title,video_id) values('reel','Rollback check',null);
   raise exception 'EMPTY_VIDEO_WAS_ACCEPTED';
  exception when check_violation then null; end;
  raise exception using errcode='P0002',message='PT_MEDIA_TEST_ROLLBACK';
 exception when sqlstate 'P0002' then if sqlerrm<>'PT_MEDIA_TEST_ROLLBACK' then raise;end if;end;
end $test$;