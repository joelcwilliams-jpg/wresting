# Wrestler Past Matches CLI

Small Python CLI for pulling a wrestler's match data from an OpenTW-compatible API endpoint and returning only past matches.

## Features

- Fetches JSON from a wrestler-specific endpoint.
- Supports query params (repeatable `--query KEY=VALUE`).
- Handles responses as either:
  - a top-level array, or
  - an object containing one of `matches`, `data`, `results`.
- Filters past matches via:
  - a boolean-like field (default: `isPast`), and/or
  - a date field (default: `date`) parsed against current UTC time.

## Requirements

- Python 3.10+
- Network access to the OpenTW API host.

## Quick start (beginner-friendly)

### 1) Open a terminal in this folder

```bash
cd /workspace/wresting
```

### 2) Make sure Python works

```bash
python3 --version
```

### 3) See all available options

```bash
python3 opentw_past_matches.py --help
```

### 4) Run against a real API

Replace `https://YOUR-OPENTW-API` with your actual API host:

```bash
python3 opentw_past_matches.py <wrestler_id> \
  --base-url "https://YOUR-OPENTW-API" \
  --path-template "/wrestlers/{wrestler_id}/matches" \
  --pretty
```

## Local test without a real API (recommended first run)

If you're new, this is the easiest way to prove the tool works.

### 1) Create a sample JSON response file

```bash
cat > sample_matches.json <<'JSON'
{
  "matches": [
    {"id": 1, "opponent": "A", "isPast": true,  "date": "2020-01-01"},
    {"id": 2, "opponent": "B", "isPast": false, "date": "2099-01-01"},
    {"id": 3, "opponent": "C", "date": "2019-01-01"}
  ]
}
JSON
```

### 2) Serve the file locally

```bash
python3 -m http.server 8000
```

Keep that terminal running.

### 3) In a second terminal, run the CLI against the local file

```bash
cd /workspace/wresting
python3 opentw_past_matches.py demo \
  --base-url "http://127.0.0.1:8000" \
  --path-template "/sample_matches.json" \
  --pretty
```

Expected result: only match IDs `1` and `3` should appear (past matches).

## More examples

Example with query parameters:

```bash
python3 opentw_past_matches.py john-cena \
  --base-url "https://YOUR-OPENTW-API" \
  --query limit=100 \
  --query include=events \
  --pretty
```

## Important

The OpenTW README can define different endpoint paths and response keys. If your API differs, adapt these flags:

- `--path-template`
- `--matches-keys`
- `--past-bool-key`
- `--date-key`

For example, if your endpoint is `/api/wrestlers/{wrestler_id}/bouts` and matches are under `items`:

```bash
python3 opentw_past_matches.py <id> \
  --base-url "https://YOUR-OPENTW-API" \
  --path-template "/api/wrestlers/{wrestler_id}/bouts" \
  --matches-keys "items" \
  --past-bool-key "past" \
  --date-key "matchDate"
```

## Output

Outputs a JSON array of filtered past matches to stdout (or `--output file.json`).


## Troubleshooting

If you see `Errno 2` / `No such file or directory`, it usually means your terminal is not in the project folder or the script path is wrong.

1. Check your current folder:

```bash
pwd
```

2. Move into the repo:

```bash
cd /workspace/wresting
```

3. Confirm the script exists:

```bash
ls -l opentw_past_matches.py
```

4. Run it again:

```bash
python3 opentw_past_matches.py --help
```

If needed, run with an absolute path (works from any folder):

```bash
python3 /workspace/wresting/opentw_past_matches.py --help
```

