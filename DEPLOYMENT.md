# NoteSpark hosting

## Architecture

- **Vercel** serves the static frontend from `frontend/`.
- **DigitalOcean Basic Droplet** runs the FastAPI, Manim, Remotion, FFmpeg, Tesseract, and Kokoro backend from the root `Dockerfile`.
- **Cloudflare R2** stores private course and generated MP4 files. The API issues short-lived download URLs only after checking generated-video ownership.
- **Supabase Postgres** stores catalog metadata. The browser does not connect to Supabase.
- **Firebase Authentication** remains the user identity provider. Frontend API requests include a Firebase ID token.

This path does not use Google Cloud Run, Firestore, or Firebase Storage. These instructions prepare the deployment but do not create or bill any cloud resources.

## Cost and workload expectations

- The selected DigitalOcean Basic Droplet is listed at **$24/month** for **2 vCPUs, 4 GiB RAM, 80 GiB SSD, and 4,000 GiB transfer**. Taxes or later price changes may apply. DigitalOcean bills a Droplet while it exists, even when powered off; destroy it in the Control Panel to stop compute billing. Check the final price and accepted payment methods in your account before creating it.
- **4 GiB RAM is a testable starting point, not a confirmed minimum.** This image runs CPU PyTorch/Kokoro, Chrome/Remotion, and FFmpeg. Build and run the container, then generate a representative video and check memory use before relying on it in production. If it runs out of memory, stop and resize or move to a larger plan rather than migrating the full library.
- Cloudflare R2 currently includes **10 GB-month** of Standard storage with no egress fees. The existing video inventory is about 1.57 GB, within that storage allowance. Operation counts and future usage still need monitoring.
- Supabase Free currently includes a **500 MB database** and can pause projects after a week of inactivity. The catalog contains metadata only, not MP4s.
- The `/generate-document-video` endpoint currently does all processing within a single HTTP request. It can take several minutes; generation has not yet been converted to a background job with status polling. Test this end-to-end before inviting users, and plan the background-job change if long requests prove unreliable.

Provider details: [DigitalOcean Droplet pricing](https://www.digitalocean.com/pricing/droplets), [Droplet billing](https://docs.digitalocean.com/products/droplets/details/pricing/), [Cloudflare R2 pricing](https://developers.cloudflare.com/r2/pricing/), and [Supabase pricing](https://supabase.com/pricing).

## First deployment: step by step

This walkthrough assumes you have already tested generation and playback on your PC. It uses:

- **Your Windows PC** to upload the Firebase service-account file, run the media migration, and configure Vercel.
- **The DigitalOcean Droplet** to build and run the backend and terminate HTTPS.
- **The provider dashboards** to create Firebase, R2, Supabase, and AI credentials.

Use your real domain and server IP in place of examples. Never paste secret values into chat, frontend code, Git, or a command that you plan to save in shell history.

### Register a domain and configure API DNS

1. Register a domain with a domain registrar. Compare the renewal price and renewal terms before purchasing; the introductory price may differ from the ongoing price.
2. Choose where to manage its DNS records. You can use the registrar's DNS service or a provider such as Cloudflare. You do not have to transfer the domain or change nameservers to use Cloudflare DNS; only change nameservers if you intend to move DNS management and have copied any existing records first.
3. Choose an API hostname under the domain, for example `api.yourdomain.com`. In the DNS provider, create an `A` record whose name is `api` and whose value is the Droplet's public IPv4 address. If using Cloudflare DNS, set the record to **DNS only** (not proxied). Do not add an `AAAA` record unless the Droplet has working IPv6 configured.
4. Allow time for DNS to update. From the Droplet, verify that the hostname resolves to the Droplet's IPv4 address:

   ```bash
   getent ahostsv4 api.yourdomain.com
   ```

   Continue to Caddy setup only after the returned address matches the Droplet. The DigitalOcean firewall must allow inbound TCP 80 and 443; keep TCP 8080 closed to public traffic.

### A. Create the required provider resources

1. **Firebase:** use the existing project. In Firebase Authentication settings, add your final frontend hostname (for example, `notespark.example.com`) to authorized domains. Under Project settings → Service accounts, create a new private-key JSON file. Keep it outside the repository. The backend needs both its project ID and this server-side key to verify sign-in tokens.
2. **Cloudflare R2:** create a private bucket. Create an R2 API token restricted to read/write access for that bucket. Record the account ID, bucket name, access key, and secret key.
3. **Supabase:** create a project, open its SQL editor, and run [`backend/supabase_schema.sql`](./backend/supabase_schema.sql). Record the project URL and the backend service-role key. Never use that service-role key in the browser.
4. **AI provider:** create a server-side Anthropic API key and choose a model ID available to that key. Gemini is optional; it can be used as a fallback. Do not copy these keys into frontend settings.

### B. Create and secure the Droplet

1. In DigitalOcean, create an Ubuntu 24.04 x86-64 Droplet. The 2-vCPU/4-GiB plan mentioned above is a starting point, not a proven capacity for generation. Add an SSH key during creation.
2. In DigitalOcean Networking → Firewalls, allow SSH (TCP 22) only from your current public IP, and HTTP/HTTPS (TCP 80/443) from anywhere. Do **not** allow public access to TCP 8080.
3. Complete the domain and API DNS setup above. The API hostname must resolve to this Droplet before enabling HTTPS.
4. From Windows PowerShell, connect using the Droplet IP:

   ```powershell
   ssh root@YOUR_DROPLET_IP
   ```

   Accept the host fingerprint on first connection. If root SSH is unavailable, use the username provided by your Droplet setup and prefix the later server commands with `sudo`.
5. In the SSH session on the Droplet, install Docker and Git:

   ```bash
   apt update
   apt install -y docker.io git
   systemctl enable --now docker
   docker --version
   ```

6. Clone this repository on the Droplet. Replace the placeholder with the repository's HTTPS or SSH clone URL. For a private repository, use a read-only deploy key; do not put a password or token in the URL.

   ```bash
   cd /opt
   git clone YOUR_REPOSITORY_CLONE_URL notespark
   cd /opt/notespark
   ```

### C. Put backend credentials on the Droplet

1. In the SSH session, create private locations for configuration and the Firebase key:

   ```bash
   mkdir -p /opt/notespark/secrets
   chown 10001:10001 /opt/notespark/secrets
   chmod 500 /opt/notespark/secrets
   install -m 600 /dev/null /opt/notespark/backend.env
   nano /opt/notespark/backend.env
   ```

2. Add the following lines to `backend.env`, replacing every example with the real value from the correct provider. Do not add quotes around values unless the value itself contains spaces.

   ```dotenv
   NOTESPARK_ENV=production
   FIREBASE_PROJECT_ID=your-firebase-project-id
   FRONTEND_ORIGINS=https://your-frontend-domain.example
   R2_ACCOUNT_ID=your-cloudflare-account-id
   R2_BUCKET=your-private-bucket-name
   R2_ACCESS_KEY_ID=your-r2-access-key
   R2_SECRET_ACCESS_KEY=your-r2-secret-key
   SUPABASE_URL=https://your-project.supabase.co
   SUPABASE_SERVICE_ROLE_KEY=your-supabase-service-role-key
   ANTHROPIC_API_KEY=your-anthropic-key
   CLAUDE_MODEL=your-enabled-anthropic-model-id
   GEMINI_API_KEY=your-gemini-key
   GEMINI_MODEL=your-enabled-gemini-model-id
   ```

   Anthropic is needed for the current scene-planning path. Gemini is optional. `FRONTEND_ORIGINS` must exactly match the browser's site origin: scheme and hostname, with no path or trailing slash.
   If you are not using Gemini, omit both `GEMINI_API_KEY` and `GEMINI_MODEL` lines rather than leaving the example placeholders.
3. Save in nano with **Ctrl+O**, **Enter**, then exit with **Ctrl+X**. Confirm permissions without printing secrets:

   ```bash
   chmod 600 /opt/notespark/backend.env
   ```

4. From a **second Windows PowerShell window on your PC**, copy the Firebase JSON key to the Droplet. Replace the local path and IP with your real ones:

   ```powershell
   scp "C:\PATH\TO\firebase-admin.json" root@YOUR_DROPLET_IP:/tmp/firebase-admin.json
   ```

   Back in the Droplet SSH session, install it at the private path and make it readable only by the container's app user (UID 10001):

   ```bash
   mv /tmp/firebase-admin.json /opt/notespark/secrets/firebase-admin.json
   chown 10001:10001 /opt/notespark/secrets/firebase-admin.json
   chmod 400 /opt/notespark/secrets/firebase-admin.json
   ```

   Never commit this JSON file. If Docker reports that its container-side key path is a directory, the Windows source path was wrong or did not point to an existing file.

### D. Build and start the backend

In the Droplet SSH session:

```bash
cd /opt/notespark
docker build -t notespark-api .
```

The first build downloads large dependencies and the Remotion browser; it can take a while. Wait for a successful build before continuing. Then start the container:

```bash
docker run -d --name notespark-api --restart unless-stopped \
  --env-file /opt/notespark/backend.env \
  -e GOOGLE_APPLICATION_CREDENTIALS=/run/secrets/firebase-admin.json \
  -p 127.0.0.1:8080:8080 \
  --mount type=bind,src=/opt/notespark/secrets/firebase-admin.json,dst=/run/secrets/firebase-admin.json,readonly \
  notespark-api
```

Port 8080 is bound to the Droplet's loopback interface; it is not exposed publicly. Check startup and test locally on the Droplet:

```bash
docker ps
docker logs --tail 50 notespark-api
curl http://127.0.0.1:8080/
```

The root endpoint should return `{"message":"NoteSpark backend is running"}`. To diagnose a failed request, use `docker logs --tail 200 notespark-api`; redact secrets before sharing logs.

### E. Enable HTTPS with Caddy

Install Caddy using its [official Ubuntu instructions](https://caddyserver.com/docs/install#debian-ubuntu-raspbian). Verify DNS for the API hostname already points to the Droplet and firewall ports 80/443 are open. Then:

```bash
nano /etc/caddy/Caddyfile
```

Replace the file contents with this block, using your actual API hostname:

```caddyfile
api.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

Apply and check the configuration:

```bash
caddy validate --config /etc/caddy/Caddyfile
systemctl reload caddy
systemctl status caddy --no-pager
curl https://api.example.com/
```

HTTPS should return the same backend-running message. Do not open port 8080 in the DigitalOcean firewall.

### F. Deploy the frontend

1. In the Vercel dashboard, import the same Git repository. Set **Root Directory** to `./`, **Build Command** to `npm run build`, and **Output Directory** to `dist`.
2. In Project Settings → Environment Variables, create `NOTESPARK_API_BASE_URL` with the value `https://api.example.com`. Select Production; select Preview only if you also add each preview origin to the backend's `FRONTEND_ORIGINS`.
3. Deploy or redeploy. Open the Vercel site, sign in, and check that Browse Lessons loads. The backend's `FRONTEND_ORIGINS` must exactly equal the frontend origin, such as `https://notespark.example.com`, or the browser will block API calls.

### G. Migrate and test before launch

1. On your PC, keep the original videos and use the same local `backend/.env` for R2/Supabase migration credentials. The migration script loads this file. From the repository root, install the Python requirements if needed, then preview without uploading:

   ```powershell
   python -m pip install -r backend/requirements.txt
   python backend/migrate_media_to_cloud.py --dry-run
   ```

2. Upload only two videos first:

   ```powershell
   python backend/migrate_media_to_cloud.py --limit 2
   ```

   Confirm those lessons appear and play on the hosted site. Only then run the full migration:

   ```powershell
   python backend/migrate_media_to_cloud.py
   ```

   Do not delete the originals until the hosted videos have been checked.
3. Upload one small test document through the hosted frontend. Confirm generation completes and the resulting video plays. Then restart the backend and play it again:

   ```bash
   docker restart notespark-api
   ```

   The generated video should remain available from R2 after restart. Check server memory and disk while testing with `docker stats --no-stream notespark-api`, `free -h`, and `df -h`.
4. Keep the service in staging if generation times out, is killed for memory, or playback fails after restart. Generation currently runs as one long HTTP request, so do not invite users until a representative document completes reliably.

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

After creating the Droplet and putting its environment file and Firebase key in place, build the image from the repository root:

```bash
docker build -t notespark-api .
```

The image includes Remotion's Chrome browser and Kokoro's English language model. The image build and Remotion bundling have been verified locally, but hosted generation on the Droplet still needs to pass the end-to-end checks below.

Run the API on the Droplet bound to localhost. Use the Firebase key mount created in the beginner walkthrough:

```bash
docker run --rm --name notespark-api-test \
  --env-file /opt/notespark/backend.env \
  -e GOOGLE_APPLICATION_CREDENTIALS=/run/secrets/firebase-admin.json \
  -p 127.0.0.1:8080:8080 \
  --mount type=bind,src=/opt/notespark/secrets/firebase-admin.json,dst=/run/secrets/firebase-admin.json,readonly \
  notespark-api
```

In another SSH session, check `curl http://127.0.0.1:8080/`. Stop the test with Ctrl+C before starting the permanent `--restart unless-stopped` container. Confirm the API starts, check memory use, and generate and play back one representative video before migrating existing media.

Generated files on the Droplet are temporary working files. The production configuration requires R2 and Supabase, where persistent videos and catalog records are stored. Do not rely on the container filesystem as the video library.

## 5. Create and secure the DigitalOcean Droplet

1. In DigitalOcean, create a **Basic Droplet** with **2 vCPUs and 4 GiB RAM** (listed at $24/month), using Ubuntu 24.04 LTS. Select a region close to you and your users; Singapore is one available region for users in Nigeria. Review the final estimate and payment requirements before clicking **Create Droplet**.
2. Add an SSH key during creation. Create a DigitalOcean Cloud Firewall and allow inbound SSH (port 22) only from your current IP, plus HTTP (80) and HTTPS (443). Do not expose port 8080 publicly.
3. Connect over SSH, install [Docker Engine](https://docs.docker.com/engine/install/ubuntu/) and Git, then clone the repository. Use a GitHub deploy key or another read-only repository credential for a private repository; do not put credentials in the clone URL or source files.
4. Create the backend environment file on the Droplet as in the beginner walkthrough above, then build the image from the repository root. Never commit or share the environment file or Firebase key.
5. Run the container bound only to localhost and restart it after reboot:

   ```bash
   docker run -d --name notespark-api --restart unless-stopped \
     --env-file backend/.env \
     -p 127.0.0.1:8080:8080 \
     notespark-api
   ```

6. Point an API DNS `A` record to the Droplet's public IP. Install [Caddy](https://caddyserver.com/docs/install#debian-ubuntu-raspbian) and configure its `/etc/caddy/Caddyfile`, replacing the example hostname:

   ```caddyfile
   api.example.com {
       reverse_proxy 127.0.0.1:8080
   }
   ```

   Reload Caddy and confirm it obtains an HTTPS certificate. If using Cloudflare DNS, leave the API record **DNS-only**; proxying can impose response time limits on the current long-running generation request.
7. Set `FRONTEND_ORIGINS` to the exact Vercel production origin and set `NOTESPARK_API_BASE_URL` in Vercel to the HTTPS API domain. Check `https://<api-domain>/` and confirm it returns the backend-running message.
8. Track Droplet resource and billing usage. Stopping or powering off the Droplet does not stop billing; destroy it if you need to stop compute charges.

## 6. Migrate local media

Run the migration from a machine that has the source files and the R2/Supabase credentials. The migration script reads `backend/.env`. Install backend dependencies with `python -m pip install -r backend/requirements.txt`.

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

Import the repository into Vercel with the repository root as the project root. Set `NOTESPARK_API_BASE_URL` to the HTTPS API domain for Production. Configure Preview deployments only if you also permit each preview origin in backend `FRONTEND_ORIGINS`. Vercel runs `npm run build`; the static output is `dist/`.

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
