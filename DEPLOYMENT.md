# NoteSpark hosting

## Architecture

- **Vercel** serves the static frontend from `frontend/`.
- **Oracle Cloud Always Free Ampere A1** runs the FastAPI, Manim, Remotion, FFmpeg, Tesseract, and Kokoro backend from the root `Dockerfile`.
- **Cloudflare R2** stores private course and generated MP4 files. The API issues short-lived download URLs only after checking generated-video ownership.
- **Supabase Postgres** stores catalog metadata. The browser does not connect to Supabase.
- **Firebase Authentication** remains the user identity provider. Frontend API requests include a Firebase ID token.

This path does not use Google Cloud Run, Firestore, or Firebase Storage. No account is created, upgraded, or billed by these deployment instructions.

## Free-tier limitations to understand first

- Oracle currently lists up to **2 OCPUs and 12 GB RAM** for Always Free Ampere A1, but capacity is not guaranteed. Oracle may reclaim an Always Free VM it considers idle under its documented 7-day utilization thresholds. Signup generally requires phone and credit/debit-card verification; a temporary authorization hold may occur. Do not upgrade the tenancy to a paid account for this plan.
- Cloudflare R2 currently includes **10 GB-month** of Standard storage with no egress fees. The existing video inventory is about 1.57 GB, within that storage allowance. Operation counts and future usage still need monitoring.
- Supabase Free currently includes a **500 MB database** and can pause projects after a week of inactivity. The catalog contains metadata only, not MP4s.
- Free tiers and provider policies can change. This is a low-cost hobby deployment, not an uptime-guaranteed production service. Complete a Linux ARM64 image build and a real video-generation smoke test before migrating all media.

Provider details: [Oracle Always Free resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm), [Cloudflare R2 pricing](https://developers.cloudflare.com/r2/pricing/), and [Supabase pricing](https://supabase.com/pricing).

## 1. Configure Firebase Authentication

1. Keep the existing Firebase project and sign-in providers. Set `FIREBASE_PROJECT_ID` on the backend to that project's ID.
2. Add the eventual Vercel production domain to Firebase Authentication's authorized domains.
3. Firebase is used only to issue and verify sign-in tokens; videos and the catalog are stored elsewhere.

## 2. Configure Cloudflare R2

1. Create a private R2 bucket. Do not enable public access.
2. Create an R2 API token restricted to object read/write access for this bucket. Keep the access key and secret private.
3. Set `R2_ACCOUNT_ID`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, and `R2_SECRET_ACCESS_KEY` on the backend and on the migration machine. The S3-compatible endpoint is derived from the account ID; `R2_ENDPOINT_URL` is only needed for a custom endpoint.
4. The backend uses private objects and presigned GET URLs. Do not place R2 credentials in frontend code.

## 3. Configure Supabase

1. Create a Supabase project and run [`backend/supabase_schema.sql`](./backend/supabase_schema.sql) in its SQL editor.
2. Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` on the backend and migration machine. The service-role key bypasses row-level security; never expose or commit it.
3. The schema denies table access to browser roles. Only the backend uses the service key.

## 4. Build and verify the backend image

Oracle's Always Free Ampere VMs use ARM64. Before provisioning or migrating media, build and run the image for that architecture:

```powershell
docker buildx build --platform linux/arm64 --load -t notespark-api .
```

Then run the image with the environment variables from [`backend/.env.example`](./backend/.env.example), a valid Firebase project ID, and `NOTESPARK_ENV=production`. Confirm that the API starts and that one representative video can be generated and played back. The current development environment does not have Docker available, so this ARM64 check has not yet been performed.

The Docker image contains local rendering dependencies and is expected to use the VM's local disk only for temporary files and active renders. Persistent videos and catalog records are stored in R2 and Supabase.

## 5. Provision the Oracle VM

1. Select the home region carefully; Always Free compute is provisioned in the tenancy's home region.
2. Create an Ampere A1 VM within the Always Free allowance (up to 2 OCPUs and 12 GB RAM in total). Capacity may be unavailable in the selected region.
3. Restrict SSH ingress to your own IP. Expose only the web ports required by your HTTPS reverse proxy; do not expose the FastAPI port directly.
4. Install Docker, copy the application and a private environment file to the VM, then build and run the container. Do not commit the environment file.
5. Configure a reverse proxy such as Caddy for HTTPS and point your API domain to the VM. If using Cloudflare DNS, make the API record DNS-only rather than proxying it; video generation can exceed reverse-proxy response time limits. Set that domain in `FRONTEND_ORIGINS`.
6. Monitor Oracle's free-tier usage and idle-instance policy. Keep the account on the Free Tier and do not provision resources outside Always Free limits.

## 6. Migrate local media

Run the migration from a machine that has the source files and the R2/Supabase credentials. Install backend dependencies with `python -m pip install -r backend/requirements.txt`.

First review the plan without uploading:

```powershell
python backend/migrate_media_to_cloud.py --dry-run
```

Then test a small batch:

```powershell
python backend/migrate_media_to_cloud.py --limit 2
```

After confirming those R2 objects and catalog records, run the full migration:

```powershell
python backend/migrate_media_to_cloud.py
```

The migration uploads every MP4 found under `frontend/videos/` and `backend/generated_videos/`, and writes corresponding Supabase entries. Existing R2 objects are skipped, so a failed run can be repeated. Previously generated videos are assigned the reserved owner `legacy-admin`; they remain invisible to regular users until an administrator changes their `owner_uid` in Supabase. Migration is explicit and is never run by the app or deployment.

Do not delete or untrack source MP4s until migration completes and the cloud copies have been checked. After verification, remove the migrated MP4s from the current Git commit in a separate change (keep thumbnails and `videos.js`) so Vercel's Git checkout does not need to fetch large files. The frontend build and `.vercelignore` exclude media from the deployment output, but cannot prevent a Git provider from checking out files that remain tracked in the source commit.

## 7. Deploy the frontend to Vercel

Import the repository into Vercel with the repository root as the project root. Set `NOTESPARK_API_BASE_URL` to the HTTPS API domain for every Vercel environment. Vercel runs `npm run build`; the static output is `dist/`.

The build fails if `NOTESPARK_API_BASE_URL` is unset and excludes MP4 and other video files from the static deployment output. `frontend/serve.py` is only a local development server and is not deployed.

### Static preview without a backend

If you only want the website UI online for now, leave `NOTESPARK_API_BASE_URL` unset in Vercel. The build will create a static preview and add a notice that generation, course-video playback, and cloud library features are not connected. Video files are deliberately excluded from `dist/`, so this does not provide a working video library. Setting `NOTESPARK_API_BASE_URL` later enables frontend requests to the separately deployed backend.

## Backend environment variables

Configure these on the VM, not in source control:

| Variable | Purpose |
|---|---|
| `NOTESPARK_ENV` | Set to `production` to require cloud media and catalog configuration |
| `FIREBASE_PROJECT_ID` | Existing Firebase Authentication project ID |
| `R2_ACCOUNT_ID`, `R2_BUCKET` | Cloudflare R2 account and private bucket |
| `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | R2 bucket credentials |
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` | Backend-only Supabase catalog access |
| `FRONTEND_ORIGINS` | Comma-separated Vercel production/preview origins allowed to call the API |
| `ANTHROPIC_API_KEY`, `CLAUDE_MODEL` | Scene-planning provider and model |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Optional Gemini provider and model |
| `GROQ_API_KEY`, `GROQ_MODEL` | Optional Groq provider and model |

`KOKORO_PYTHON` and `NOTESPARK_REMOTION_DIR` are set by the Docker image.

## Local checks

- `npm run build` validates static frontend packaging.
- `python backend/migrate_media_to_cloud.py --dry-run` confirms which local media files are planned for migration without contacting cloud services.
- Cloud playback and authenticated routes require configured Firebase Authentication, R2, and Supabase.
