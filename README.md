# Certificate Expiration Tracker

[![CI](https://github.com/momonala/certificate-expiration/actions/workflows/ci.yml/badge.svg)](https://github.com/momonala/certificate-expiration/actions/workflows/ci.yml)

Monitors iOS provisioning profile expiration dates and adds a Google Calendar event for each one.

## Prerequisites

- Python 3.12+
- Xcode installed (provisioning profiles in `~/Library/Developer/Xcode/UserData/Provisioning Profiles/`)
- Google Cloud service account with Calendar API enabled

## Configuration

Non-secret settings live in `pyproject.toml`'s `[tool.config]` (view with `uv run config --all`); a few remaining constants are still hardcoded in source.

| Location | Setting | Description |
|----------|---------|-------------|
| `pyproject.toml` `[tool.config]` | `calendar_file` | Path to the event-ID tracking JSON |
| `pyproject.toml` `[tool.config]` | `google_creds_file` | Path to the GCP service account JSON |
| `src/main.py` | `PROVISIONING_PROFILES_DIR` | Directory scanned when no `--profile` is given |
| `src/config.py` | `TIMEZONE` | Timezone for the calendar event and date display |
| `.env` | `CALENDAR_ID` | Google Calendar to add events to |
| `src/gcal.py` | `colorId` | Calendar event color (11 = red) |

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/momonala/certificate-expiration.git
   cd certificate-expiration
   ```

2. Install dependencies:
   ```bash
   uv sync
   ```

3. Create `google_application_credentials.json` with your Google Cloud service account credentials:
   ```json
   {
     "type": "service_account",
     "project_id": "YOUR_PROJECT_ID",
     "private_key_id": "...",
     "private_key": "...",
     "client_email": "...@...iam.gserviceaccount.com",
     "client_id": "...",
     "auth_uri": "https://accounts.google.com/o/oauth2/auth",
     "token_uri": "https://oauth2.googleapis.com/token"
   }
   ```

4. Copy `.env.example` to `.env` and set your calendar:
   ```
   CALENDAR_ID=YOUR_CALENDAR_ID
   ```


## Running

```bash
uv run cert-exp
```

Scans Xcode's provisioning profiles directory, prints each app's expiry and creates or updates its calendar event. `uv run cert-exp --profile path/to/embedded.mobileprovision --bundle-id ID` checks one profile instead; the iOS deploy script passes the built app's own profile this way. `--bundle-id` names the app when the profile is a wildcard one. `uv run cert-exp clear` removes all local Xcode provisioning profiles (useful to force Xcode to re-fetch fresh ones); `--bundle-id ID` removes only that app's and its extensions' profiles, so deploys of different apps can run at the same time.

Any failure exits non-zero: an unreadable profile, a missing `CALENDAR_ID`, or a Calendar API error. A tracked event that was deleted from the calendar is recreated.

## Project Structure

```
certificate-expiration/
├── src/
│   ├── main.py                          # Entry point (typer CLI) - parses certs, updates calendar events
│   ├── profile.py                       # Parses .mobileprovision files into ProvisioningProfile
│   ├── gcal.py                          # Google Calendar event creation/updates
│   ├── config.py                        # Exposes [tool.config] via `uv run config`
│   └── env.py                           # Loads CALENDAR_ID from .env
├── .env.example                         # Stub credentials used in CI; copy to .env (not committed)
├── google_application_credentials.json  # GCP service account (not committed)
├── app_calendar_events.json             # Persisted mapping of app → calendar event ID
└── pyproject.toml                       # Project config and dependencies
```

## Architecture

```mermaid
flowchart LR
    subgraph Local
        Certs[".mobileprovision files"]
        JSON[(app_calendar_events.json)]
    end
    subgraph External
        GCal[Google Calendar API]
    end
    subgraph App
        Main[src/main.py]
    end
    
    Certs --> Main
    JSON <--> Main
    Main --> GCal
```

## Key Concepts

| Concept | Description |
|---------|-------------|
| Provisioning Profile | `.mobileprovision` file containing iOS app signing certificate with expiration date |
| App name | Last component of the bundle ID (`org.mnalavadi.Trace` → `Trace`), so a bundle ID rename keeps the same calendar event |
| Event tracking | Maps app names to Google Calendar event IDs for updates vs creates |
| Day-before reminder | Calendar events are created for 1 day before actual expiration |

## Data Flow

1. **Read** - The `--profile` file, or every `.mobileprovision` in the Xcode directory
2. **Parse** - Load the embedded property list; take the bundle ID from `application-identifier` and `ExpirationDate`
3. **Filter** - When scanning, skip app names ending in `Tests`/`Widget(s)` and keep the latest-expiring profile per app name
4. **Calendar** - Create/update Google Calendar event for day before expiration

## Storage

| File | Purpose |
|------|---------|
| `app_calendar_events.json` | Maps app names to Google Calendar event IDs for idempotent updates |
| `google_application_credentials.json` | GCP service account credentials |
| `.env` | `CALENDAR_ID` |

## External API Dependencies

| Service | Auth Method | Notes |
|---------|-------------|-------|
| Google Calendar API | Service account JSON | Requires calendar sharing with service account email |
