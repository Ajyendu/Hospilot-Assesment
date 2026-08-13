# Hospilot Assessment — Ajyendu Chaudhary

Vercel-ready submission for the Hospilot full-stack take-home.

## What’s here

| Path | Purpose |
|------|---------|
| `index.html` | Landing hub (two buttons) |
| `dashboard.html` | CarePlus HIS + Hospilot widget |
| `api/` | Vercel serverless: login / create session / poll |
| `lib/hospilot.js` | Shared Hospilot API helpers |
| `server.js` | Local Express server (optional) |
| `rag/` | Part 2 Ask Hospilot (run locally) |
| `ASSESSMENT.md` | Full write-up |

## Deploy on Vercel (direct)

1. Go to [vercel.com/new](https://vercel.com/new)
2. Import **`Ajyendu/Hospilot-Assesment`**
3. Leave **Root Directory** empty (project root)
4. Framework preset: **Other** (or leave default)
5. Add Environment Variables:

| Name | Value |
|------|--------|
| `HOSPILOT_USERNAME` | sandbox username |
| `HOSPILOT_PASSWORD` | sandbox password |
| `HOSPILOT_BASE_URL` | `https://hospilot.carer.ai` (optional) |
| `CANDIDATE_PREFIX` | `[CANDIDATE-ajyendu]` (optional) |

6. Deploy

Live hub → **Widget** button → create a goal → **View Full Plan**.

Do **not** commit real credentials. Use Vercel env vars only.

## Local run (widget)

```bash
cp .env.example .env
npm install
npm run dev
```

Open http://localhost:3000

## Local run (Ask Hospilot / Part 2)

```bash
cd rag
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # GEMINI_API_KEY=
python data/seed.py
uvicorn app:app --port 8000
```

## Candidate prefix

All session goals are auto-prefixed with `[CANDIDATE-ajyendu]`. Keep test sessions to a handful.
