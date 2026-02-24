#!/usr/bin/env python3
"""CLI tool to fetch and filter a wrestler's past matches from OpenTW-style APIs."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen


@dataclass
class ApiConfig:
    base_url: str
    path_template: str
    timeout: float


def _truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y", "past"}
    return bool(value)


def _parse_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(float(value), tz=timezone.utc)
        except (OverflowError, ValueError):
            return None
    if not isinstance(value, str):
        return None

    cleaned = value.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"

    for fmt in (None, "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            if fmt is None:
                dt = datetime.fromisoformat(cleaned)
            else:
                dt = datetime.strptime(cleaned, fmt)
            if dt.tzinfo is None:
                return dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue
    return None


def _extract_matches(payload: Any, keys: list[str]) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [m for m in payload if isinstance(m, dict)]

    if isinstance(payload, dict):
        for key in keys:
            candidate = payload.get(key)
            if isinstance(candidate, list):
                return [m for m in candidate if isinstance(m, dict)]

    raise ValueError(
        "Unable to find a list of matches in API response. "
        f"Tried root payload + keys: {', '.join(keys)}"
    )


def _filter_past_matches(
    matches: Iterable[dict[str, Any]],
    bool_key: str | None,
    date_key: str | None,
) -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc)
    filtered: list[dict[str, Any]] = []

    for match in matches:
        is_past = False

        if bool_key and bool_key in match:
            is_past = _truthy(match[bool_key])

        if not is_past and date_key and date_key in match:
            dt = _parse_datetime(match[date_key])
            if dt and dt <= now:
                is_past = True

        if is_past:
            filtered.append(match)

    return filtered


def fetch_matches(config: ApiConfig, wrestler_id: str, query: dict[str, str]) -> Any:
    path = config.path_template.format(wrestler_id=wrestler_id)
    url = urljoin(config.base_url.rstrip("/") + "/", path.lstrip("/"))
    if query:
        url = f"{url}?{urlencode(query)}"

    req = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "opentw-past-matches-cli/1.0",
        },
    )

    try:
        with urlopen(req, timeout=config.timeout) as resp:
            raw = resp.read().decode("utf-8")
    except HTTPError as exc:
        raise RuntimeError(f"API returned HTTP {exc.code} for {url}") from exc
    except URLError as exc:
        raise RuntimeError(f"Unable to reach API endpoint {url}: {exc.reason}") from exc

    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("API response is not valid JSON") from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fetch wrestler matches and return only past matches."
    )
    parser.add_argument("wrestler_id", help="Wrestler identifier used in the endpoint path")
    parser.add_argument(
        "--base-url",
        default=os.environ.get("OPENTW_BASE_URL", "https://opentw-api.example.com"),
        help="Base API URL (or OPENTW_BASE_URL env var)",
    )
    parser.add_argument(
        "--path-template",
        default="/wrestlers/{wrestler_id}/matches",
        help="Endpoint path template with {wrestler_id} placeholder",
    )
    parser.add_argument(
        "--query",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="Optional query parameter (repeatable)",
    )
    parser.add_argument(
        "--matches-keys",
        default="matches,data,results",
        help="Comma-separated keys to try when response is an object",
    )
    parser.add_argument(
        "--past-bool-key",
        default="isPast",
        help="Boolean-like field identifying past matches (set empty to disable)",
    )
    parser.add_argument(
        "--date-key",
        default="date",
        help="Date/time field used to infer past matches if bool key is absent",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="Request timeout in seconds",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional output file path. Defaults to stdout.",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print output JSON",
    )
    return parser


def _parse_query(raw_query: list[str]) -> dict[str, str]:
    query: dict[str, str] = {}
    for item in raw_query:
        if "=" not in item:
            raise ValueError(f"Invalid --query value '{item}'. Use KEY=VALUE.")
        key, value = item.split("=", 1)
        query[key] = value
    return query


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        query = _parse_query(args.query)
        config = ApiConfig(
            base_url=args.base_url,
            path_template=args.path_template,
            timeout=args.timeout,
        )
        payload = fetch_matches(config, args.wrestler_id, query)
        matches = _extract_matches(payload, [k.strip() for k in args.matches_keys.split(",") if k.strip()])
        past = _filter_past_matches(
            matches,
            bool_key=args.past_bool_key.strip() or None,
            date_key=args.date_key.strip() or None,
        )
    except (ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    text = json.dumps(past, indent=2 if args.pretty else None, ensure_ascii=False)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
