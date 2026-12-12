from contextlib import redirect_stderr
import json
import hashlib
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch

from courtlistener_scotus_fetch import (
    build_collection_specs,
    courtlistener_request_json,
    fetch_collection,
    main,
)


MODULE_PATH = Path(__file__).with_name("courtlistener_scotus_fetch.py")


class CourtListenerScotusFetchContractTests(unittest.TestCase):
    def test_fetch_module_exists(self) -> None:
        self.assertTrue(MODULE_PATH.is_file(), "SCOTUS fetch module is missing")

    def test_collection_specs_scope_clusters_and_opinions_to_scotus_tail(self) -> None:
        specs = {spec.name: spec for spec in build_collection_specs("2022-06-30")}

        cluster_query = parse_qs(urlparse(specs["clusters"].initial_url).query)
        opinion_query = parse_qs(urlparse(specs["opinions"].initial_url).query)

        self.assertEqual(cluster_query["docket__court"], ["scotus"])
        self.assertEqual(cluster_query["date_filed__gt"], ["2022-06-30"])
        self.assertEqual(opinion_query["cluster__docket__court"], ["scotus"])
        self.assertEqual(opinion_query["cluster__date_filed__gt"], ["2022-06-30"])

    def test_fetch_collection_resumes_and_deduplicates_api_ids(self) -> None:
        spec = build_collection_specs("2022-06-30")[0]
        pages = {
            spec.initial_url: {
                "next": "https://example.test/page-2",
                "results": [{"id": 1}, {"id": 2}],
            },
            "https://example.test/page-2": {
                "next": None,
                "results": [{"id": 2}, {"id": 3}],
            },
        }

        with TemporaryDirectory() as directory:
            output_dir = Path(directory)
            first = fetch_collection(
                spec,
                output_dir=output_dir,
                token="test-token",
                request_json=lambda url, _token: pages[url],
                max_pages=1,
            )
            self.assertFalse(first.completed)
            self.assertEqual(first.record_count, 2)

            second = fetch_collection(
                spec,
                output_dir=output_dir,
                token="test-token",
                request_json=lambda url, _token: pages[url],
            )
            self.assertTrue(second.completed)
            self.assertEqual(second.record_count, 3)

            rows = [
                json.loads(line)
                for line in second.output_path.read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual([row["id"] for row in rows], [1, 2, 3])
            self.assertFalse(second.checkpoint_path.exists())
            manifest = json.loads(second.manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["record_count"], 3)
            self.assertEqual(
                manifest["sha256"],
                hashlib.sha256(second.output_path.read_bytes()).hexdigest(),
            )

            third = fetch_collection(
                spec,
                output_dir=output_dir,
                token="test-token",
                request_json=lambda _url, _token: self.fail(
                    "completed collection should not spend another API request"
                ),
            )
            self.assertTrue(third.completed)
            self.assertEqual(third.record_count, 3)

    def test_fetch_collection_requires_stable_numeric_ids(self) -> None:
        spec = build_collection_specs("2022-06-30")[0]

        with TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "stable integer id"):
                fetch_collection(
                    spec,
                    output_dir=Path(directory),
                    token="test-token",
                    request_json=lambda _url, _token: {
                        "next": None,
                        "results": [{"case_name": "missing id"}],
                    },
                )

    def test_request_json_sends_token_and_retries_rate_limit(self) -> None:
        attempts = []
        sleeps = []

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return b'{"next": null, "results": []}'

        def open_url(request, *, timeout):
            attempts.append((request, timeout))
            if len(attempts) == 1:
                raise HTTPError(
                    request.full_url,
                    429,
                    "Too Many Requests",
                    {"Retry-After": "2"},
                    None,
                )
            return Response()

        result = courtlistener_request_json(
            "https://example.test/api",
            "secret-token",
            open_url=open_url,
            sleep=sleeps.append,
        )

        self.assertEqual(result, {"next": None, "results": []})
        self.assertEqual(len(attempts), 2)
        self.assertEqual(attempts[0][0].get_header("Authorization"), "Token secret-token")
        self.assertEqual(sleeps, [2.0])

    def test_cli_fails_closed_when_token_is_missing(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with redirect_stderr(io.StringIO()):
                with self.assertRaisesRegex(SystemExit, "2"):
                    main(["--collection", "clusters", "--max-pages", "1"])


if __name__ == "__main__":
    unittest.main()
