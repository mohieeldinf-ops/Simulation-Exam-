# Deploying to Railway

Step-by-step guide to make the OraSpark Exam Simulator accessible to candidates over the public internet.

---

## Prerequisites

1. **GitHub account** — sign up free at <https://github.com> if you don't have one
2. **Railway account** — sign up free at <https://railway.com> (sign in with GitHub)
3. **Git installed on your computer** — check with `git --version` in PowerShell. If missing: <https://git-scm.com/download/win>

---

## Step 1 — Put the code on GitHub

Open PowerShell in the `web` folder:

```powershell
cd "C:\OraSpark Claude AI\Courses\AI Course\Claude\Claude code test\web"
git init
git add .
git commit -m "OraSpark exam simulator — initial commit"
```

Then on GitHub:
1. Click **New repository** (top right `+` menu)
2. Name it `oraspark-exam` (or anything)
3. Set it to **Private** (recommended — keeps your code from being public)
4. Click **Create repository**
5. Copy the two commands GitHub shows under "push an existing repository", run them in PowerShell. They look like:

```powershell
git remote add origin https://github.com/YOUR-USERNAME/oraspark-exam.git
git branch -M main
git push -u origin main
```

---

## Step 2 — Create the Railway project

1. Go to <https://railway.com/new>
2. Click **Deploy from GitHub repo**
3. Authorize Railway to access your GitHub if asked
4. Pick the `oraspark-exam` repo
5. Railway starts building. **Wait for the first deploy to finish** (~3 minutes)

---

## Step 3 — Add a persistent volume (critical!)

Without this, your database and uploaded PDFs disappear on every restart.

1. In your Railway project, click your service (the box that appeared)
2. Top tabs → **Variables** → **+ New Variable** → add:
   - **Key:** `ORASPARK_DATA_DIR`
   - **Value:** `/data`
3. Top tabs → **Settings** → scroll to **Volumes** → **+ New Volume**
   - **Mount path:** `/data`
   - **Size:** 1 GB is plenty
4. Save — Railway redeploys

---

## Step 4 — Set the secrets

Still in **Variables**, add these:

| Key | Value |
|---|---|
| `ORASPARK_ADMIN_PASSWORD` | A strong password you'll use to sign in as admin |
| `ORASPARK_SECRET` | A long random string (32+ chars). Generate one at <https://1password.com/password-generator/> |

After adding, Railway redeploys automatically (~30 seconds).

---

## Step 5 — Get your public URL

1. **Settings** tab → **Networking** section → click **Generate Domain**
2. Railway gives you something like `oraspark-exam-production.up.railway.app`
3. Open it in your browser — you should see the OraSpark welcome page
4. Sign in at `/admin/login` with the password you set in Step 4

---

## Step 6 (optional) — Use exam.oraspark.com instead

1. In Railway **Settings → Networking** → **+ Custom Domain** → type `exam.oraspark.com`
2. Railway shows you a CNAME record (e.g. `target.railway.app`)
3. Go to where you manage oraspark.com DNS (Cloudflare / Namecheap / GoDaddy / wherever)
4. Add a CNAME record:
   - **Name/Host:** `exam`
   - **Value/Target:** the value Railway gave you
   - **TTL:** Auto (or 300)
5. Wait 5–30 minutes for DNS to propagate
6. Railway will show a green check next to the domain when ready — and HTTPS is set up automatically

---

## Updating the app later

After any code change locally, push to GitHub:
```powershell
git add .
git commit -m "describe what you changed"
git push
```
Railway detects the push and redeploys automatically.

---

## Troubleshooting

**Build fails** — check the **Deployments** tab → click the failed deploy → read the log. Most common: missing dependency in `requirements.txt`.

**App crashes on start** — check **Deployments → View Logs** for the error. Usually a missing env var.

**"Internal Server Error" when uploading PDF** — check that the volume is mounted and `ORASPARK_DATA_DIR=/data` is set.

**Database resets after redeploy** — the volume isn't mounted correctly. Go back to Step 3.

**Login keeps failing** — `ORASPARK_ADMIN_PASSWORD` env var contains the password you should type. If you forgot it, change it in Variables and Railway redeploys.

---

## Costs

- **Hobby plan** ($5/month, includes $5 of usage credit): more than enough for a few hundred candidate sessions per month
- **Free trial:** $5 one-time credit, lasts for a small project for ~2-3 weeks
- After credit runs out, billing kicks in based on actual usage (CPU + memory + storage hours)

For a small course, expect $3–7/month total.
