# PharmaTop AI — Android Beta 0.1.0

**Release baseline (15 Dec 2026):** PharmaTop Learning **1.1.6**, code 86, and PharmaTop Admin **0.6.0**. This experiment lives in its own branch and package (`co.pharmatop.ai.beta`). Neither existing Android application, branch, account system nor production Supabase project is changed.

## Offline evaluation (no credentials needed)
- The application includes 18 Arabic/English starter reference cards, with identifiable NIH/NLM, FDA and Merck Manual source links, plus 1,070 DailyMed label-index records derived from PharmaTop Learning's existing local index. These records are metadata, not full monographs, diagnoses, personalized advice, or comprehensive coverage.
- Offline retrieval is deterministic keyword matching, explicitly labelled "بحث محلي", not generative AI. A missing answer produces an abstention.
- Chat history is local, copy/share and clear history are available. No authentication, push, or production student data. Data backup is disabled.
- Education only, not clinical diagnosis, personalized doses or treatment. The rule-based privacy and clinical filters are not exhaustive; use synthetic/de-identified learning questions only.
- Test build is signed with a CI debug key. It is not a production release; future test versions may require uninstalling the beta if the key changes (which clears beta history).

## Enable the actual cloud model (not deployed yet)
The included Cloudflare Worker uses Workers AI's multilingual Qwen3 model, with a server-side test code and global daily quota. It first retrieves the starter evidence; for unknown questions containing English medical terms, it attempts MedlinePlus health-topic search. When sources are insufficient it abstains. It attaches retrieved source URLs instead of trusting model-generated citations. Reference links do not certify that each generated claim is accurate; independent scientific validation is required.

1. Use a **Cloudflare Workers Free** account (do not activate a paid plan).
2. The project owner deploys the Worker from the `ai-beta/server` folder, using Cloudflare's official Wrangler CLI: `npx wrangler deploy`. The configuration includes Workers AI and a SQLite Durable Object quota binding. Do not put account secrets in source files.
3. Add a random, private 32+ character test access code with `npx wrangler secret put TEST_ACCESS_CODE`. Do not paste provider keys into the app or the repository.
4. In the test APK, open settings. Enter the HTTPS `https://YOUR-WORKER.YOUR-SUBDOMAIN.workers.dev/ask` endpoint, the test access code, and consent.
5. Ask an educational question and compare the online response with offline references and expected answers. The code is held for the session only; the app sends only the current question, not all chat history. The Worker caps model attempts at 25 per day and rejects invalid access, and Cloudflare's own free quota remains the upper limit. No fee-free unlimited cloud service is promised.

The server source is prepared but not deployed or live-tested. No funds, keys, personal medical data or student accounts are required for the offline APK. Review cloud provider terms and scientific accuracy before any real release.

## Test
`node tests/engine.test.cjs` validates normalization, bilingual lookup, privacy gates, clinical limits and source URL allowlisting. The CI workflow builds and verifies the distinct APK.
