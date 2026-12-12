"""Fetch a resumable Supreme Court JSONL tail from CourtListener."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import time
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


API_ROOT = "https://www.courtlistener.com/api/rest/v4"


@dataclass(frozen=True)
class CollectionSpec:
    name: str
    initial_url: str


@dataclass(frozen=True)
class FetchResult:
    name: str
    output_path: Path
    checkpoint_path: Path
    manifest_path: Path
    record_count: int
    completed: bool


def _url(endpoint: str, parameters: dict[str, str]) -> str:
    return f"{API_ROOT}/{endpoint}/?{urlencode(parameters)}"


def build_collection_specs(cutoff: str) -> list[CollectionSpec]:
    """Return the two complete case-law collections needed for a SCOTUS tail."""

    return [
        CollectionSpec(
            name="clusters",
            initial_url=_url(
                "clusters",
                {
                    "docket__court": "scotus",
                    "date_filed__gt": cutoff,
                    "order_by": "id",
                },
            ),
        ),
        CollectionSpec(
            name="opinions",
            initial_url=_url(
                "opinions",
                {
                    "cluster__docket__court": "scotus",
                    "cluster__date_filed__gt": cutoff,
                    "order_by": "id",
                },
            ),
        ),
    ]


def courtlistener_request_json(
    url: str,
    token: str,
    *,
    open_url: Callable[..., Any] = urlopen,
    sleep: Callable[[float], None] = time.sleep,
    max_attempts: int = 6,
) -> dict[str, Any]:
    """Get one CourtListener page while honoring bounded retry responses."""

    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "Authorization": f"Token {token}",
            "User-Agent": "legal10-scotus-tail/1.0",
        },
    )
    for attempt in range(1, max_attempts + 1):
        try:
            with open_url(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("CourtListener response is not a JSON object")
            return payload
        except HTTPError as exc:
            retryable = exc.code == 429 or 500 <= exc.code <= 599
            if not retryable or attempt == max_attempts:
                raise
            header_value = exc.headers.get("Retry-After") if exc.headers else None
            try:
                delay = float(header_value) if header_value is not None else 0.0
            except ValueError:
                delay = 0.0
            if delay <= 0:
                delay = min(2 ** (attempt - 1), 60)
            sleep(delay)
    raise RuntimeError("CourtListener request exhausted retries")


def _read_seen_ids(output_path: Path) -> set[int]:
    seen: set[int] = set()
    if not output_path.exists():
        return seen
    with output_path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            row = json.loads(line)
            value = row.get("id")
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError(
                    f"existing JSONL row {line_number} has no stable integer id"
                )
            seen.add(value)
    return seen


def _write_checkpoint(path: Path, *, next_url: str, record_count: int) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(
            {"next_url": next_url, "record_count": record_count},
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_manifest(
    path: Path,
    *,
    spec: CollectionSpec,
    output_path: Path,
    record_count: int,
) -> None:
    payload = {
        "collection": spec.name,
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "record_count": record_count,
        "sha256": _sha256(output_path),
        "source_url": spec.initial_url,
    }
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def fetch_collection(
    spec: CollectionSpec,
    *,
    output_dir: Path,
    token: str,
    request_json: Callable[[str, str], dict[str, Any]] = courtlistener_request_json,
    max_pages: int | None = None,
) -> FetchResult:
    """Fetch one paginated collection, resuming from a durable checkpoint."""

    if not token.strip():
        raise ValueError("CourtListener API token is required")
    if max_pages is not None and max_pages < 1:
        raise ValueError("max_pages must be at least one")

    raw_dir = output_dir / "raw"
    checkpoint_dir = output_dir / "checkpoints"
    manifest_dir = output_dir / "manifests"
    raw_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)
    output_path = raw_dir / f"{spec.name}.jsonl"
    checkpoint_path = checkpoint_dir / f"{spec.name}.json"
    manifest_path = manifest_dir / f"{spec.name}.json"

    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("source_url") != spec.initial_url:
            raise ValueError(
                f"completed {spec.name} manifest uses a different source URL"
            )
        if not output_path.exists():
            raise ValueError(f"completed {spec.name} manifest has no JSONL file")
        if manifest.get("sha256") != _sha256(output_path):
            raise ValueError(f"completed {spec.name} JSONL checksum differs from manifest")
        seen_ids = _read_seen_ids(output_path)
        if manifest.get("record_count") != len(seen_ids):
            raise ValueError(f"completed {spec.name} record count differs from manifest")
        return FetchResult(
            name=spec.name,
            output_path=output_path,
            checkpoint_path=checkpoint_path,
            manifest_path=manifest_path,
            record_count=len(seen_ids),
            completed=True,
        )

    seen_ids = _read_seen_ids(output_path)
    next_url = spec.initial_url
    if checkpoint_path.exists():
        checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
        next_url = checkpoint["next_url"]

    pages_read = 0
    completed = False
    while next_url:
        page = request_json(next_url, token)
        results = page.get("results")
        if not isinstance(results, list):
            raise ValueError("CourtListener response has no results list")

        with output_path.open("a", encoding="utf-8", newline="\n") as stream:
            for row in results:
                value = row.get("id") if isinstance(row, dict) else None
                if not isinstance(value, int) or isinstance(value, bool):
                    raise ValueError("CourtListener row has no stable integer id")
                if value in seen_ids:
                    continue
                stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
                seen_ids.add(value)
            stream.flush()
            os.fsync(stream.fileno())

        pages_read += 1
        next_value = page.get("next")
        if next_value is not None and not isinstance(next_value, str):
            raise ValueError("CourtListener response has an invalid next URL")
        next_url = next_value
        if next_url:
            _write_checkpoint(
                checkpoint_path,
                next_url=next_url,
                record_count=len(seen_ids),
            )
        else:
            checkpoint_path.unlink(missing_ok=True)
            completed = True
            _write_manifest(
                manifest_path,
                spec=spec,
                output_path=output_path,
                record_count=len(seen_ids),
            )

        if max_pages is not None and pages_read >= max_pages:
            break

    return FetchResult(
        name=spec.name,
        output_path=output_path,
        checkpoint_path=checkpoint_path,
        manifest_path=manifest_path,
        record_count=len(seen_ids),
        completed=completed,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch the CourtListener SCOTUS JSONL tail after an SCDB cutoff.",
    )
    parser.add_argument("--cutoff", default="2022-06-30")
    parser.add_argument(
        "--collection",
        choices=("all", "clusters", "opinions"),
        default="all",
    )
    parser.add_argument("--max-pages", type=int)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / "datasets"
        / "courtlistener-scotus",
    )
    parser.add_argument(
        "--token-env",
        default="COURTLISTENER_API_TOKEN",
        help="Environment variable containing the CourtListener API token.",
    )
    args = parser.parse_args(argv)

    token = os.environ.get(args.token_env, "").strip()
    if not token:
        parser.error(f"required token environment variable is missing: {args.token_env}")

    specs = build_collection_specs(args.cutoff)
    if args.collection != "all":
        specs = [spec for spec in specs if spec.name == args.collection]

    for spec in specs:
        result = fetch_collection(
            spec,
            output_dir=args.output,
            token=token,
            max_pages=args.max_pages,
        )
        print(
            json.dumps(
                {
                    "collection": result.name,
                    "completed": result.completed,
                    "output_path": str(result.output_path),
                    "record_count": result.record_count,
                },
                sort_keys=True,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
