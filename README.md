# Alternance Automation

Personal project built in **2025** to automate spontaneous internship (*alternance*) applications. Instead of manually searching companies, finding contact emails, and writing each cover letter, this script handles the full pipeline: discover businesses on Google Maps, enrich them with AI, generate personalized emails, and send them with attachments.

> **Note:** This repository contains example configuration only. Copy the templates, fill in your own profile, and keep secrets in a local `.env` file (never commit it).

## What it does

1. **Company discovery** — Searches Google Maps Places API over a geographic grid around a target location (latitude/longitude). The grid splits a radius into cells so more businesses are found than a single search would return.

2. **Contact enrichment** — Sends batches of company names and websites to Google Gemini, which looks up contact emails (often from legal notices on company sites) and writes a short French summary of each company.

3. **Personalized outreach** — For each company with a valid email, Gemini drafts a spontaneous application email in HTML, tailored to the company profile and the candidate profile defined in your config files.

4. **Email delivery** — Sends each message via Gmail SMTP with your CV and other files attached from the profile folder.

## Project structure

```
Alternance Automation/
├── main.py                          # Entry point
├── requirements.txt
├── .env.example                     # Copy to .env and add your API keys
└── data/
    └── example/                     # Profile folder (name = CLI argument)
        ├── configuration_example.json   # Search area, email settings, signature
        ├── request_example.json         # Candidate profile for AI personalization
        └── attached_files/              # CV and other attachments (PDF, etc.)
```

Each profile lives under `data/<profile_name>/` with files named `configuration_<profile_name>.json` and `request_<profile_name>.json`.

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Environment variables

Copy `.env.example` to `.env` and set:

| Variable | Purpose |
|----------|---------|
| `GOOGLE_MAPS_API_KEY` | Google Maps Places API (Text Search, Nearby Search, Place Details) |
| `GEMINI_API_KEY` | Google Gemini API for email lookup and letter generation |

### 3. Create your profile

1. Copy `data/example/` to `data/<your_name>/`.
2. Rename `configuration_example.json` → `configuration_<your_name>.json`.
3. Rename `request_example.json` → `request_<your_name>.json`.
4. Edit both JSON files with your real information.
5. Put your CV in `data/<your_name>/attached_files/`.

### Configuration file (`configuration_*.json`)

| Field | Description |
|-------|-------------|
| `mail` | Gmail address used to send applications |
| `password` | Gmail [App Password](https://support.google.com/accounts/answer/185833) (not your main password) |
| `subject` | Email subject line |
| `query` | Google Maps search query (e.g. `"agence événementielle"`) |
| `place` | `[latitude, longitude]` center of the search area |
| `distance` | Search radius in meters |
| `grid_size` | Odd number; grid dimension for splitting the area (e.g. `5` → 5×5 cells) |
| `signature` | HTML email signature appended to each message |
| `test` | If `true`, runs a limited search and sends emails to yourself instead of companies |

### Request file (`request_*.json`)

| Field | Description |
|-------|-------------|
| `name` | Your full name |
| `mail_langage` | Language for generated emails (e.g. `"french"`) |
| `description` | Background and motivation for the AI to use |
| `job_title` | Target role |
| `job_type` | e.g. `"alternance"` |
| `company_type` | Type of companies you are targeting |
| `mail_instructions` | Tone and structure hints for the cover letter |

## Usage

Run with your profile folder name as the only argument:

```bash
python main.py example
```

With `"test": true` in configuration, the script performs a short discovery run and sends test emails to your own address. Set `"test": false` only when you are ready to contact real companies.

## How the grid search works

The script builds an odd-sized grid (e.g. 5×5) centered on your coordinates. Each cell triggers a separate Places API search, which helps cover a large area without missing businesses at the edges. Results are deduplicated before enrichment.

## APIs and costs

- **Google Maps Places API** — Billed per request; enable Places API in Google Cloud Console.
- **Google Gemini** — Used for batch enrichment and email writing; check current pricing on Google AI Studio.

## Disclaimer

Use responsibly. Mass unsolicited email may violate terms of service or anti-spam rules in your jurisdiction. This tool was built for personal job search automation; review each message and respect company preferences. Always start with `test: true`.

## License

Personal project — use and adapt as you wish.
