[[_TOC_]]

# Problem

I want to build an application using Google Firebase that has the following components:

1. Python based data producer
1. Server to capture the messages
1. Web based display

## Python based data producer

This produces JSON records at a rate of 1 per second and publishes to Google Firebase
The record has the following structure:

```json
{
  "id": "012023003434",
  "timestamp": "<the time when the message was produced",
  "stockTicker": "MSFT",
  "stock": 112.0
}
```

## Server to capture messages

The server must be able to capture the messages

## Web based display

This should present the data that has been captured. Examples below:

- A table that shows the count of records per ticker captured in the last 30 minutes
- A table that shows the latest ticker price and the time stamp when it was last captured
- A top level summary showing how many seconds ago was the last record received

# Solution

## Architecture

Firebase Realtime Database (RTDB) is itself the "server that captures messages", so no
custom backend is required. The producer writes directly to RTDB and the browser subscribes
directly to RTDB — RTDB pushes live updates to every connected client.

```
producer.py  --push-->  Firebase Realtime Database  --realtime onValue-->  web/index.html
 (Python)                (capture + storage)                                (dashboard)
```

Each record is stored under `/ticks` with a server-generated push key (which preserves
insertion / FIFO order) and carries an extra `ts` field (epoch milliseconds) so the web app
can efficiently query the last 30 minutes via `orderByChild("ts")` + `startAt(...)`.

## Files

| File                  | Purpose                                                            |
| --------------------- | ------------------------------------------------------------------ |
| `producer.py`         | Python producer: pushes one tick record per second to RTDB.        |
| `web/index.html`      | Static dashboard: live counts, latest prices, and "seconds ago".   |
| `database.rules.json` | RTDB rules with an index on `ts` for the 30-minute range query.    |
| `requirements.txt`    | Python dependencies (`firebase-admin`, `python-dotenv`).           |
| `.env.example`        | Template for producer configuration. Copy to `.env`.               |
| `.gitignore`          | Keeps secrets (`.env`, service-account key) out of source control. |

## Setup

### 1. Create the Firebase project

1. Go to the [Firebase console](https://console.firebase.google.com/) and create a project.
2. Build → **Realtime Database** → Create Database (start in test mode for local dev).
3. Deploy the rules in `database.rules.json` (console → Realtime Database → Rules, paste,
   Publish). The `.indexOn: ["ts"]` entry is required for the dashboard's range query.

### 2. Configure and run the Python producer

1. Project settings → **Service accounts** → Generate new private key. Save it as
   `serviceAccountKey.json` in this folder (already git-ignored).
2. Copy `.env.example` to `.env` and set `FIREBASE_DB_URL` to your database URL.
3. Install and run:

   ```powershell
   pip install -r requirements.txt
   python producer.py
   ```

   You should see one `published ...` line per second, and records appearing under `/ticks`
   in the Firebase console.

### 3. Run the web dashboard

1. Open `web/index.html` and paste your **web app config** into `firebaseConfig`
   (Project settings → General → Your apps → Web app). Only `apiKey`, `authDomain`,
   `databaseURL`, and `projectId` are needed.
2. Serve the folder (RTDB's web SDK needs an `http://` origin, not `file://`):

   ```powershell
   python -m http.server 8000 --directory web
   ```

3. Open <http://localhost:8000> — the tables and the "last record received Ns ago" summary
   update live.

## Notes

- **Security:** the sample rules allow public read/write for easy local testing. Before any
  real deployment, lock them down (e.g. require Firebase Auth, and restrict writes to the
  producer's service account via Cloud Functions or authenticated rules).
- **Record retention:** RTDB keeps everything you push. For a long-running producer, add a
  scheduled cleanup (Cloud Function) that deletes ticks older than your retention window, or
  cap history from the producer.
- **FIFO ordering:** push keys are chronologically ordered, so reading `/ticks` in key order
  yields first-in-first-out delivery.

---

# Implementation details

## Firebase project

https://console.firebase.google.com/project/realtimedemo-7feda/overview

---

# How does Google RTDB store JSON with various structures ?

## How Firebase Realtime Database stores data

RTDB is **not** a document/collection store like Firestore. The entire database is **one big JSON tree** — a single hierarchical object. There are no tables, rows, or "documents" as separate typed entities. Everything is nested keys and values from a single root.

```json
{
  "ticks": {
    "-Nabc123": {
      "id": "01",
      "stockTicker": "MSFT",
      "stock": 112.0,
      "ts": 1755940530123
    },
    "-Nabc124": {
      "id": "02",
      "stockTicker": "AAPL",
      "stock": 201.5,
      "ts": 1755940531123
    }
  }
}
```

Key facts:

- **Paths are keys.** Any location is addressed by a path like `/ticks/-Nabc123/stock`. You can read or write at any depth.
- **Leaf values only** are `string`, `number`, `boolean`, or `null`. Everything else is a nested object of keys. There are **no arrays** — a JSON array you push gets stored as an object with integer-like keys (`"0"`, `"1"`, ...).
- **Push keys** (from `push()`, the `-Nabc123` above) are auto-generated, chronologically sortable IDs. That's what gives you FIFO ordering.
- **Writing `null` deletes** that path.

## What if you store 2+ different JSON structures?

**It just works — RTDB is schemaless.** There is no schema validation at the storage layer, so heterogeneous shapes can coexist happily under the same parent:

```json
{
  "ticks": {
    "-Nabc123": { "stockTicker": "MSFT", "stock": 112.0, "ts": 1755940530123 },
    "-Nabc124": {
      "symbol": "AAPL",
      "price": 201.5,
      "currency": "USD",
      "epoch": 1755940531123
    },
    "-Nabc125": { "note": "market closed", "ts": 1755940532123 }
  }
}
```

RTDB stores all three without complaint. The consequences land on **you, at read time**, not at write time:

1. **Your consumers must handle every shape.** The dashboard reads `r.stockTicker`, `r.stock`, `r.ts`. For record `-Nabc124` those are all `undefined`, so counts/prices break or show blanks. Mixed shapes = defensive, branchy client code.

2. **Queries need a consistent field.** `orderByChild("ts")` + `startAt(...)` only works for records that actually have a `ts` child. A record using `epoch` instead is **excluded** from that query (and RTDB allows only **one** `orderByChild` per query). So mixed timestamp field names silently drop records from your 30-minute window.

3. **Indexes are per-path.** `.indexOn: ["ts"]` in your rules indexes only `ts`. Records with a differently named key aren't covered.

## Recommendations

- **One shape per path.** Keep `/ticks` homogeneous. If you genuinely have multiple record types, give each its own top-level branch: `/ticks`, `/alerts`, `/heartbeats`. This keeps each query/index clean and lets consumers subscribe to only what they care about.
- **Version your schema** if it may evolve: include a `"schema": 1` (or `"type": "tick"`) field so consumers can branch deterministically, and migrate old records or support both versions explicitly.
- **Enforce shape with security rules** if you want the write to be rejected. RTDB rules can validate structure, e.g.:

```json
{
  "rules": {
    "ticks": {
      ".indexOn": ["ts"],
      "$id": {
        ".validate": "newData.hasChildren(['stockTicker', 'stock', 'ts'])",
        "stock": { ".validate": "newData.isNumber()" },
        "ts": { ".validate": "newData.isNumber()" },
        "stockTicker": { ".validate": "newData.isString()" }
      }
    }
  }
}
```

With this, a write missing those fields (or with wrong types) is **rejected** — the closest RTDB gets to a schema. If you need real schema guarantees and richer typing, that's where **Firestore** (still schemaless but document-oriented, with better indexing) or a relational DB fits better.

Bottom line: RTDB will happily store mixed JSON structures, but it pushes the cost onto reads, queries, and indexes — so keep each path to a single, versioned shape and use validation rules to enforce it.
