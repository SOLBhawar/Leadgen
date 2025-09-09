import argparse
import requests
import json
from bs4 import BeautifulSoup
import google.generativeai as genai
import re  # added for placeholder cleanup
import os  # for environment variable loading
from dotenv import load_dotenv
load_dotenv()  # take environment variables from .env file
# Apollo API is not used in this version
# -------------------------
# CONFIG
# -------------------------
CLEARBIT_API = "https://autocomplete.clearbit.com/v1/companies/suggest?query={}"
EMPLOYEE_RANGE = "50-200"  # Hardcoded fallback
GENAI_MODEL = "gemini-1.5-flash"  # Use lightweight fast model

# -------------------------
# FUNCTIONS
# -------------------------

def fetch_companies(keyword, limit=5):
    """Fetch companies from Clearbit Autocomplete API."""
    url = CLEARBIT_API.format(keyword)
    resp = requests.get(url, timeout=10)
    if resp.status_code != 200:
        return []
    companies = resp.json()
    # Keep only entries that have a domain (avoid incomplete suggestions)
    filtered = [c for c in companies if c.get("domain")]
    return filtered[:limit]


def scrape_insights(domain, limit=3):
    """Scrape company homepage and extract 2-3 textual insights."""
    insights = []
    try:
        resp = requests.get(f"https://{domain}", timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        if resp.status_code != 200:
            return insights
        soup = BeautifulSoup(resp.text, "html.parser")
        # Extract text from meta + first paragraphs
        for tag in soup.find_all(["p", "meta"], limit=15):
            text = tag.get("content") if tag.name == "meta" else tag.get_text()
            if text:
                cleaned = text.strip()
                if 40 < len(cleaned) < 200:  # reasonable length
                    insights.append(cleaned)
            if len(insights) >= limit:
                break
    except Exception:
        pass
    return insights


def generate_message(company, industry, insights):
    """Use Google Gemini to generate a personalized outreach message."""
    prompt = f"""
    You are a B2B sales rep. Write a concise personalized outreach email for the company "{company}".
    Industry: {industry}
    Insights: {', '.join(insights) if insights else 'Use high-level industry trend (no generic filler).'}
    Requirements:
    - Provide a Subject line (start with 'Subject:') then a blank line, then a 3-5 sentence body.
    - Do NOT use any placeholders or bracketed tokens like [Name], [Company Name], [Your Company].
    - Use the actual company name naturally once early; avoid repeating it excessively.
    - No boilerplate phrases like "We'd love for you to", "I'm reaching out" unless rephrased uniquely.
    - Make it feel bespoke referencing a specific insight (if available) without copying it verbatim.
    Return only the email text.
    """
    try:
        model = genai.GenerativeModel(GENAI_MODEL)
        response = model.generate_content(prompt)
        raw = response.text.strip()
        return clean_message(raw, company)
    except Exception as e:
        return f"(Message generation failed: {e})"


# -------------------------
# UTILITIES (added)
# -------------------------
PLACEHOLDER_PATTERN = re.compile(r"\[[^\]]+\]")

def clean_message(msg: str, company: str) -> str:
    """Remove bracket placeholders (e.g., [Name]) and lightly sanitize output."""
    def _repl(m):
        content = m.group(0)[1:-1].lower()
        if "company" in content:
            return company
        return ""  # drop other placeholders like [Name]
    cleaned = PLACEHOLDER_PATTERN.sub(_repl, msg)
    # Collapse >2 blank lines
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()

def normalize_company_name(name: str, domain: str) -> str:
    """Ensure we have a reasonable company name; fallback to domain root if missing."""
    if not name or not str(name).strip():
        base = (domain or "").split(".")[0].replace("-", " ")
        return base.title() if base else domain
    return str(name).strip()


# -------------------------
# MAIN
# -------------------------
def main():
    parser = argparse.ArgumentParser(description="B2B Lead Generator with Clearbit + Gemini")
    parser.add_argument("--industry", required=True, help="Industry keyword to search companies")
    parser.add_argument("--size", default=EMPLOYEE_RANGE, help="Employee range (default hardcoded)")
    parser.add_argument("--location", required=True, help="Company location")
    parser.add_argument("--output", default="leads.json", help="Output JSON file")

    args = parser.parse_args()

    # Configure Gemini API key from environment
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit("GEMINI_API_KEY not set in environment (.env)")
    genai.configure(api_key=api_key)

    companies = fetch_companies(args.industry)

    leads = []
    for comp in companies:
        name = normalize_company_name(comp.get("name"), comp.get("domain"))
        domain = comp.get("domain")
        insights = scrape_insights(domain)
        message = generate_message(name, args.industry, insights)

        lead = {
            "company_name": name,
            "domain": domain,
            "employee_range": args.size,
            "location": args.location,
            "insights": insights,
            "personalized_message": message
        }
        leads.append(lead)

    # Save as pretty JSON
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(leads, f, indent=4, ensure_ascii=True)

    print(f"[✓] Leads saved to {args.output}")


if __name__ == "__main__":
    main()
