# Team setup

## Current scope

The extension calls `GET /health`. FastAPI queries the SQLite products table and returns:

```json
{"status": "ok", "database": "connected"}
```

A failed database request returns HTTP 503. No feature endpoints, searches, product screens, analysis, or seed routine are implemented.

## Shared foundation

- `backend/schema.sql` defines starter product and analysis tables linked by product ID.
- `contracts/analysis.example.json` preserves the proposed JSON as a planning reference. It is not served or calculated by the API.
- `extension/api.js` owns the local backend address, request timeout, and connection-error handling.
- Startup creates missing tables and preserves existing records. Schema changes to existing tables will require migrations later.

## Working together

Each teammate installs the dependencies, starts their local API, and loads the extension using the README. Each machine has its own SQLite file. Share code and schema through Git; keep database files, virtual environments, and secrets out of Git. Agree on product IDs and response fields before adding features.
