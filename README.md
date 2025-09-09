# LeadGen

A lightweight B2B lead generation helper that:
- Fetches company suggestions via Clearbit Autocomplete (used because Apollo API access is not available on trials).
- Scrapes each company homepage for a few short textual insights (simple heuristic parsing of meta and paragraph tags).
- Generates a concise personalized outreach message using Google Gemini (Gemini 1.5 Flash model).
- Saves output as an ASCII-only JSON file (`leads.json`).

## Requirements
- Python 3.9+
- Network access (HTTP requests to company domains + Clearbit + Gemini API)
- A valid Gemini API key.

## Environment Variable Setup
The script expects the environment variable `GEMINI_API_KEY` to be set. The key is NOT hardcoded for security reasons.

### 1. Create a `.env` file (already supported)
Create a file named `.env` in the project root:
```
GEMINI_API_KEY=YOUR_REAL_KEY_HERE
```

## Install Dependencies
Install required libraries (add to a requirements file if you wish):
```powershell
pip install requests beautifulsoup4 google-generativeai
```

## Usage Example
Run the script with industry, size, and location:
```powershell
python leads.py --industry "artificial intelligence" --size "1000+" --location "Europe"
```
This produces `leads.json` similar to:
```json
[
  {
    "company_name": "Example Corp",
    "domain": "example.com",
    "employee_range": "1000+",
    "location": "Europe",
    "insights": ["Short extracted insight ..."],
    "personalized_message": "Subject: ...\n\nBody ..."
  }
]
```

## Output Characteristics
- ASCII-only JSON (ensures portability / avoids Unicode complications).
- Messages attempt to avoid placeholders like `[Name]` and boilerplate phrasing.
- Company names normalized if Clearbit returns blank.

## Why Clearbit Instead of Apollo?
Apollo's API is not accessible on the free / trial tier at the time of building this, so Clearbit Autocomplete was used as a pragmatic alternative. With Apollo access, enrichment (titles, verified emails, funding, tech stack) could further personalize messaging.

## Potential Improvements (Future)
- Add retry / backoff for transient network failures.
- Deduplicate and rank insights for higher relevance.
- Add optional enrichment sources (Crunchbase, LinkedIn scraping proxies, etc.).
- Introduce a thin caching layer to avoid repeat scrapes.
- Provide CLI switch to control message length / tone.

## Security Notes
- Never commit real API keys. Use `.gitignore` to exclude `.env` (add it if not already).
- Rotate keys if accidentally exposed.

## Disclaimer
Generated outreach content should be reviewed by a human before sending to ensure compliance and appropriateness.
