# PharmaTop Learning backend integration — 2026-12-15

Target project: PharmaTop-Learning (ldjhohgzrrawbnigzlyg). Do not apply these migrations to PharmaTop-App or blindly replay them on the live project. The four migration files in this branch record additions to an existing schema, not a complete clean-install baseline.

Source verified locally: PharmaTop Learning 1.1.1 / versionCode 81. PharmaAuth ROOT and NotificationImageCache HOST already target the intended project. Do not overwrite the original source zip or signing configuration.

## Deployed additions
- Media posts/images/reactions, private pt-media bucket, paginated pt_media_page_v1 RPC.
- pt_set_display_name_v1, private pt-avatars bucket and owner-scoped avatar table. Existing avatar builder uses validated cosmetic user metadata, not photo storage; do not migrate without client changes.
- Rx cases, private answer keys, attempts, pt_rx_save_v1 and pt_rx_get_admin_v1 admin-only checks, pt_rx_submit_v1 server-side exact-set grading. Plus only; no XP awarded by this RPC.
- Books catalog and individual entitlements, private pt-books bucket.
- Weekly opt-in arena RPCs and private tables. Gate disabled; 30-member cohorts; XP from server ledger.
- Offline replay RPC and private tables. Gate disabled; 0 approved offline keys; only 4 live lesson keys. No clinical approval inferred from generated manifests. Receipt-time clock policy; no trusted historical refill or offline Rx replay yet.

## Verified
- 34 tables across public and learning_private, RLS enabled on all; 4 private storage buckets.
- Transactional tests rolled back: arena join/retry/leave; offline gate and approved-fixture receipt/retry/conflicting payload; media draft isolation, published visibility, own book entitlement, Plus Rx visibility, Rx grading/retry; ordinary-user admin check and private key privileges.
- Local Node tests offline.test.cjs, v069-offline-sync.test.cjs, v087-arena.test.cjs, v088-arena-profile.test.cjs passed.
- 2 existing profiles retained; no admin role assigned.
- Security advisor reports existing SECURITY DEFINER warnings and disabled leaked-password protection; review rather than claim full security clearance.

## Release blockers
- Confirm intended admin identity and enroll MFA before allowing admin operations. Never promote a guessed account.
- Verify all lesson key manifests against independently approved clinical content; review content rights. Offline gate stays disabled until clock/expiry/cross-device, approved keys, replay and recovery acceptance criteria are met. Arena gate stays disabled until full rollover/privacy and Android tests.
- Code 81 still has temporary PT_FREE_RX_TRIAL=true; turn off and test standalone + mixed journey Plus-only before release.
- Implement student native Media feed, Rx and book client integrations; integrate Admin APK, notification delivery with authorized Firebase configuration, verify signed Android update and new install. No privileged API key in either APK.
- No production APK built or deployed by these migrations.
