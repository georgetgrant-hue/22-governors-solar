import os
import sys
import json
import urllib.request
import urllib.error
from datetime import datetime, timezone

# ============================================================================
# 22 GOVERNORS - SUNSTRONG CONNECT 15-MINUTE CLOUD COLLECTOR
# Logs into SunStrong Connect (edp-api.edp.sunstrongmonitoring.com),
# reads current Solar (kW), Home Usage (kW), and Net Grid (kW),
# and stores a 15-minute snapshot into Supabase.
# ============================================================================

SUNSTRONG_AUTH_URL = "https://edp-api.edp.sunstrongmonitoring.com/v1/auth/okta/signin"
SUNSTRONG_GRAPHQL_URLS = [
    "https://edp-api-graphql.edp.sunstrongmonitoring.com/graphql",
    "https://edp-api-graphql.mysunstrong.com/graphql",
]

HEADERS_BASE = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "apollographql-client-name": "SunStrongConnectMobile",
    "apollographql-client-version": "1.1.2",
    "originatingfrom": "MOBILE",
    "User-Agent": "SunStrongConnect/1.1.2 (iPhone; iOS 18.0)"
}

def http_post(url, payload, extra_headers=None):
    headers = dict(HEADERS_BASE)
    if extra_headers:
        headers.update(extra_headers)
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"\n=== HTTP ERROR from {url} ===")
        print(f"Status: {e.code} {e.reason}")
        print(f"Headers: {dict(e.headers)}")
        print(f"Body: {body}")
        print("=== END HTTP ERROR ===\n")
        raise

def authenticate_sunstrong(email, password):
    # Auth endpoint needs clean headers — no GraphQL client headers
    auth_headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "SunStrongConnect/1.1.2 (iPhone; iOS 18.0)"
    }
    
    payload = {
        "username": email,
        "password": password,
        "stateToken": None
    }
    
    try:
        resp = http_post(SUNSTRONG_AUTH_URL, payload, auth_headers)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"\n=== AUTH FAILED ===")
        print(f"Payload sent: {json.dumps(payload)}")
        print(f"Headers sent: {json.dumps(auth_headers)}")
        print(f"Status: {e.code}")
        print(f"Body: {body}")
        print("=== END AUTH FAILED ===\n")
        raise
    
    # Check for sessionToken (Okta returns this on successful signin)
    if "sessionToken" in resp:
        return resp["sessionToken"], resp
    
    # If Okta returned a stateToken, MFA is required
    if "stateToken" in resp:
        print(f"Okta requires MFA. Factors: {resp.get('factors', [])}")
        raise RuntimeError("MFA is required but not implemented in this script.")
    
    # Unexpected response
    print(f"Unexpected Okta response: {json.dumps(resp, indent=2)}")
    raise RuntimeError(f"Authentication returned unexpected response: {list(resp.keys())}")

def fetch_live_power(token, site_id_override=None):
    auth_headers = {"Authorization": f"Bearer {token}"}

    # Step 1: Discover Site Key if not provided in GitHub Secrets
    site_key = site_id_override
    if not site_key:
        user_query = {
            "query": "query { currentUser { sites { siteKey name } } }"
        }
        for gql_url in SUNSTRONG_GRAPHQL_URLS:
            try:
                res = http_post(gql_url, user_query, auth_headers)
                sites = (((res.get("data") or {}).get("currentUser") or {}).get("sites")) or []
                if sites:
                    site_key = sites[0].get("siteKey")
                    break
            except Exception:
                continue

    if not site_key:
        raise RuntimeError("Could not auto-discover Site Key. Add SUNSTRONG_SITE_KEY to GitHub Secrets if needed.")

    # Step 2: Query Current Live Power Snapshot (Solar kW, Home Load kW, Grid Net kW)
    power_query = {
        "query": """
        query CurrentPower($siteKey: String!) {
            currentPower(siteKey: $siteKey) {
                production
                consumption
                grid
                timestamp
            }
        }
        """,
        "variables": {"siteKey": site_key}
    }

    last_err = None
    for gql_url in SUNSTRONG_GRAPHQL_URLS:
        try:
            res = http_post(gql_url, power_query, auth_headers)
            cp = (res.get("data") or {}).get("currentPower")
            if cp is not None:
                solar_kw = round(float(cp.get("production") or 0.0), 3)
                home_kw = round(float(cp.get("consumption") or 0.0), 3)
                # Grid convention: Positive = Importing from Grid, Negative = Exporting to Grid
                if cp.get("grid") is not None:
                    grid_kw = round(float(cp.get("grid")), 3)
                else:
                    grid_kw = round(home_kw - solar_kw, 3)
                return solar_kw, home_kw, grid_kw
        except Exception as e:
            last_err = e

    raise RuntimeError(f"Unable to query currentPower from SunStrong GraphQL: {last_err}")

def save_to_supabase(supabase_url, supabase_key, solar_kw, home_kw, grid_kw, source="sunstrong_cloud"):
    endpoint = f"{supabase_url.rstrip('/')}/rest/v1/solar_snapshots"
    headers = {
        "apikey": supabase_key,
        "Authorization": f"Bearer {supabase_key}",
        "Content-Type": "application/json",
        "Prefer": "return=minimal"
    }
    payload = {
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "solar_kw": solar_kw,
        "home_kw": home_kw,
        "grid_kw": grid_kw,
        "source": source
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(endpoint, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status

def main():
    email = os.environ.get("SUNSTRONG_EMAIL", "").strip()
    password = os.environ.get("SUNSTRONG_PASSWORD", "").strip()
    site_key = os.environ.get("SUNSTRONG_SITE_KEY", "").strip() or None
    supabase_url = os.environ.get("SUPABASE_URL", "").strip()
    supabase_key = os.environ.get("SUPABASE_SERVICE_KEY", "").strip()

    if not all([email, password, supabase_url, supabase_key]):
        print("ERROR: Missing required GitHub Secrets (SUNSTRONG_EMAIL, SUNSTRONG_PASSWORD, SUPABASE_URL, SUPABASE_SERVICE_KEY).")
        sys.exit(1)

    print("1. Authenticating with SunStrong Connect...")
    token, _ = authenticate_sunstrong(email, password)

    print("2. Fetching live solar, home, and grid power (kW)...")
    solar_kw, home_kw, grid_kw = fetch_live_power(token, site_key)
    print(f"   -> Solar: {solar_kw:.3f} kW | Home: {home_kw:.3f} kW | Grid: {grid_kw:+.3f} kW")

    print("3. Saving 15-minute snapshot to Supabase...")
    status = save_to_supabase(supabase_url, supabase_key, solar_kw, home_kw, grid_kw)
    print(f"   -> Saved! (HTTP {status})")

if __name__ == "__main__":
    main()
