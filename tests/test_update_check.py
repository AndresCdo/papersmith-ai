"""The release notice: smith says when a newer papersmith-ai is on PyPI.

Every test injects the fetcher, the clock, the environment and the cache
path, so none of them reaches the network. The CLI tests replace the
module's default fetcher instead, and fail if it is called when it must not
be.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from papersmith import __version__
from papersmith.cli import main
from papersmith.core import doctor
from papersmith.core import init as init_module
from papersmith.core import update_check

DAY = 24 * 3600


def _no_fetch() -> str | None:
    raise AssertionError("the update check reached for the network")


class _Fetcher:
    def __init__(self, result: str | None) -> None:
        self.result = result
        self.calls = 0

    def __call__(self) -> str | None:
        self.calls += 1
        return self.result


class _Scratch(unittest.TestCase):
    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.tmp = Path(holder.name).resolve()
        self.cache = self.tmp / "cache" / "papersmith" / "latest.json"
        self.channel = update_check.Channel("pip", "python -m pip install -U papersmith-ai")

    def run_check(self, fetch, *, installed="0.87.0", env=None, now=1_000_000.0):
        return update_check.check(env=env if env is not None else {}, now=now, fetch=fetch,
                                  path=self.cache, installed=installed, channel=self.channel)


class VersionComparisonTests(_Scratch):
    def test_newer_release_names_both_versions_and_the_channel_command(self) -> None:
        result = self.run_check(_Fetcher("0.88.0"))
        self.assertEqual(result.state, "newer")
        notice = result.notice()
        self.assertEqual(notice["installed"], "0.87.0")
        self.assertEqual(notice["latest"], "0.88.0")
        self.assertEqual(notice["command"], "python -m pip install -U papersmith-ai")
        self.assertEqual(notice["workspace_command"], "smith upgrade")
        message = result.message()
        for fragment in ("0.88.0", "0.87.0", "python -m pip install -U papersmith-ai", "smith upgrade"):
            self.assertIn(fragment, message)

    def test_equal_older_and_pre_release_yield_no_notice(self) -> None:
        for latest in ("0.87.0", "0.86.3", "0.88.0rc1", "0.88.0.dev2", "0.88.0a1", "0.88.0b1"):
            with self.subTest(latest=latest):
                self.cache.unlink(missing_ok=True)
                result = self.run_check(_Fetcher(latest))
                self.assertIsNone(result.notice())
                self.assertIsNone(result.message())

    def test_numeric_comparison_not_lexical(self) -> None:
        self.assertEqual(self.run_check(_Fetcher("0.100.0"), installed="0.99.9").state, "newer")


class FailureTests(_Scratch):
    def test_network_failure_timeout_and_malformed_answers_yield_nothing(self) -> None:
        def raises(error):
            def fetch():
                raise error
            return fetch

        for fetch in (raises(urllib.error.URLError("offline")), raises(TimeoutError()),
                      raises(OSError("reset")), _Fetcher(None), _Fetcher(""), _Fetcher(42)):
            with self.subTest(fetch=fetch):
                self.cache.unlink(missing_ok=True)
                result = self.run_check(fetch)
                self.assertEqual(result.state, "unavailable")
                self.assertIsNone(result.notice())

    def test_default_fetcher_never_raises_and_bounds_its_timeout(self) -> None:
        seen = {}

        def opener(request, timeout):
            seen["url"], seen["timeout"] = request.full_url, timeout
            raise urllib.error.URLError("offline")

        with mock.patch.object(update_check.urllib.request, "urlopen", opener):
            self.assertIsNone(update_check.fetch_latest())
        self.assertEqual(seen["url"], "https://pypi.org/pypi/papersmith-ai/json")
        self.assertLessEqual(seen["timeout"], 2)

    def test_default_fetcher_reads_info_version_and_rejects_malformed_json(self) -> None:
        class Answer(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        for body, expected in ((b'{"info": {"version": "0.88.0"}}', "0.88.0"),
                               (b"not json", None), (b'{"info": []}', None), (b"[]", None)):
            with self.subTest(body=body), mock.patch.object(
                    update_check.urllib.request, "urlopen", lambda *a, **k: Answer(body)):
                self.assertEqual(update_check.fetch_latest(), expected)

    def test_unreadable_or_corrupt_cache_is_treated_as_absent(self) -> None:
        self.cache.parent.mkdir(parents=True)
        for content in ("{broken", "[]", '{"version": 3, "checked_at": "x"}'):
            with self.subTest(content=content):
                self.cache.write_text(content, encoding="utf-8")
                fetch = _Fetcher("0.88.0")
                self.assertEqual(self.run_check(fetch).state, "newer")
                self.assertEqual(fetch.calls, 1)


class CacheTests(_Scratch):
    def test_fresh_cache_is_reused_without_fetching(self) -> None:
        self.run_check(_Fetcher("0.88.0"), now=1_000_000.0)
        stored = json.loads(self.cache.read_text(encoding="utf-8"))
        self.assertEqual(stored["version"], "0.88.0")
        result = self.run_check(_no_fetch, now=1_000_000.0 + DAY - 1)
        self.assertEqual(result.state, "newer")
        self.assertEqual(result.latest, "0.88.0")

    def test_stale_cache_is_fetched_again(self) -> None:
        self.run_check(_Fetcher("0.88.0"), now=1_000_000.0)
        fetch = _Fetcher("0.89.0")
        result = self.run_check(fetch, now=1_000_000.0 + DAY + 1)
        self.assertEqual(fetch.calls, 1)
        self.assertEqual(result.latest, "0.89.0")
        self.assertEqual(json.loads(self.cache.read_text(encoding="utf-8"))["version"], "0.89.0")

    def test_a_failed_attempt_is_not_retried_within_the_day(self) -> None:
        self.run_check(_Fetcher(None), now=1_000_000.0)
        self.assertEqual(self.run_check(_no_fetch, now=1_000_000.0 + 60).state, "unavailable")

    def test_cache_path_follows_xdg_cache_home(self) -> None:
        self.assertEqual(update_check.cache_path({"XDG_CACHE_HOME": "/x/cache"}),
                         Path("/x/cache/papersmith/latest.json"))
        self.assertEqual(update_check.cache_path({}),
                         Path.home() / ".cache" / "papersmith" / "latest.json")

    def test_write_leaves_no_temporary_file_behind(self) -> None:
        self.run_check(_Fetcher("0.88.0"))
        self.assertEqual(sorted(p.name for p in self.cache.parent.iterdir()), ["latest.json"])


class OptOutTests(_Scratch):
    def test_opt_out_and_ci_never_fetch_and_yield_nothing(self) -> None:
        self.run_check(_Fetcher("0.88.0"))  # a fresh cache that would say "newer"
        for env in ({"PAPERSMITH_NO_UPDATE_CHECK": "1"}, {"CI": "true"}, {"CI": "1"}):
            with self.subTest(env=env):
                result = self.run_check(_no_fetch, env=env)
                self.assertEqual(result.state, "disabled")
                self.assertIsNone(result.notice())

    def test_opt_out_set_to_zero_keeps_the_check(self) -> None:
        self.assertEqual(self.run_check(_Fetcher("0.88.0"),
                                        env={"PAPERSMITH_NO_UPDATE_CHECK": "0"}).state, "newer")


class ChannelTests(unittest.TestCase):
    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.tmp = Path(holder.name).resolve()
        self.site = self.tmp / "lib" / "python3.12" / "site-packages" / "papersmith"

    def channel(self, prefix: Path, *, direct_url=None, package_dir=None, env=None):
        return update_check.detect_channel(prefix=prefix, direct_url=direct_url,
                                           package_dir=package_dir or self.site, env=env or {})

    def test_pipx(self) -> None:
        found = self.channel(self.tmp / ".local" / "share" / "pipx" / "venvs" / "papersmith-ai")
        self.assertEqual(found, update_check.Channel("pipx", "pipx upgrade papersmith-ai"))

    def test_uv_tool(self) -> None:
        found = self.channel(self.tmp / ".local" / "share" / "uv" / "tools" / "papersmith-ai")
        self.assertEqual(found, update_check.Channel("uv", "uv tool upgrade papersmith-ai"))

    def test_plain_pip(self) -> None:
        found = self.channel(self.tmp / "venv")
        self.assertEqual(found, update_check.Channel("pip", "python -m pip install -U papersmith-ai"))

    def test_git_checkout_running_from_its_tree(self) -> None:
        checkout = self.tmp / "papersmith-ai"
        (checkout / ".git").mkdir(parents=True)
        package = checkout / "src" / "papersmith"
        package.mkdir(parents=True)
        found = self.channel(self.tmp / "venv", package_dir=package)
        self.assertEqual(found.name, "checkout")
        self.assertEqual(found.command,
                         f"git -C {checkout} pull && python -m pip install -e {checkout}")

    def test_editable_install_from_direct_url(self) -> None:
        checkout = self.tmp / "clone"
        found = self.channel(self.tmp / "venv", direct_url={
            "url": checkout.as_uri(), "dir_info": {"editable": True}})
        self.assertEqual(found.name, "checkout")
        self.assertEqual(found.command,
                         f"git -C {checkout} pull && python -m pip install -e {checkout}")

    def test_pipx_install_of_a_clone(self) -> None:
        checkout = self.tmp / "clone"
        found = self.channel(self.tmp / "pipx" / "venvs" / "papersmith-ai",
                             direct_url={"url": checkout.as_uri(), "dir_info": {}})
        self.assertEqual(found.command, f"git -C {checkout} pull && pipx install --force {checkout}")

    def test_git_url_install(self) -> None:
        url = "https://github.com/LIAUNAL/papersmith-ai.git"
        vcs = {"url": url, "vcs_info": {"vcs": "git", "commit_id": "abc"}}
        self.assertEqual(self.channel(self.tmp / "pipx" / "venvs" / "papersmith-ai",
                                      direct_url=vcs).command,
                         f"pipx install --force git+{url}")
        self.assertEqual(self.channel(self.tmp / "venv", direct_url=vcs).command,
                         f'python -m pip install --upgrade --force-reinstall "papersmith-ai @ git+{url}"')

    def test_default_detection_never_raises(self) -> None:
        found = update_check.detect_channel()
        self.assertIsInstance(found.command, str)
        self.assertTrue(found.command)


def _capture(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    """`smith status` and `smith doctor` through the CLI, the fetcher replaced."""

    @classmethod
    def setUpClass(cls) -> None:
        holder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(holder.cleanup)
        cls.tmp = Path(holder.name).resolve()
        cls.workspace = cls.tmp / "update-paper"
        init_module.initialize(cls.workspace, run_npm=False, run_env=False)

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        environ = {key: value for key, value in os.environ.items()
                   if key not in ("PAPERSMITH_NO_UPDATE_CHECK", "CI")}
        environ["XDG_CACHE_HOME"] = holder.name
        patcher = mock.patch.dict(os.environ, environ, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def fetch_returns(self, version):
        fetcher = _Fetcher(version)
        patcher = mock.patch.object(update_check, "fetch_latest", fetcher)
        patcher.start()
        self.addCleanup(patcher.stop)
        return fetcher

    def test_status_json_carries_the_update_field_when_newer(self) -> None:
        self.fetch_returns("99.0.0")
        code, out, _ = _capture(["status", str(self.workspace), "--json"])
        self.assertEqual(code, 0)
        update = json.loads(out)["update"]
        self.assertEqual(update["latest"], "99.0.0")
        self.assertEqual(update["installed"], __version__)
        self.assertTrue(update["command"])

    def test_status_json_update_is_null_when_current_and_status_still_works(self) -> None:
        self.fetch_returns(__version__)
        code, out, err = _capture(["status", str(self.workspace), "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertIsNone(payload["update"])
        self.assertEqual(payload["project_name"], "update-paper")
        self.assertNotIn("is out", err)

    def test_human_status_prints_the_notice_as_a_note(self) -> None:
        self.fetch_returns("99.0.0")
        code, out, err = _capture(["status", str(self.workspace)])
        self.assertEqual(code, 0)
        self.assertIn("Workspace: update-paper", out)
        self.assertIn("note: papersmith-ai 99.0.0 is out", err)
        self.assertIn("smith upgrade", err)

    def test_network_failure_never_changes_the_status_exit_code(self) -> None:
        def offline():
            raise urllib.error.URLError("offline")
        with mock.patch.object(update_check, "fetch_latest", offline):
            code, out, err = _capture(["status", str(self.workspace), "--json"])
        self.assertEqual(code, 0)
        self.assertIsNone(json.loads(out)["update"])

    def test_opt_out_reaches_no_fetcher(self) -> None:
        os.environ["PAPERSMITH_NO_UPDATE_CHECK"] = "1"
        with mock.patch.object(update_check, "fetch_latest", _no_fetch):
            code, out, _ = _capture(["status", str(self.workspace), "--json"])
        self.assertEqual(code, 0)
        self.assertIsNone(json.loads(out)["update"])

    def _release_row(self, report) -> dict:
        rows = [row for row in report["rows"] if row["item"] == "latest release"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["area"], "framework")
        return rows[0]

    def report(self) -> dict:
        return doctor.build_report(self.workspace, backend=None, backend_error="test")

    def test_doctor_row_warns_when_newer(self) -> None:
        self.fetch_returns("99.0.0")
        row = self._release_row(self.report())
        self.assertEqual(row["state"], "warn")
        self.assertIn("99.0.0", row["detail"])
        self.assertIn("smith upgrade", row["detail"])

    def test_doctor_row_ok_when_current(self) -> None:
        self.fetch_returns(__version__)
        self.assertEqual(self._release_row(self.report())["state"], "ok")

    def test_doctor_row_unavailable_or_disabled_does_not_worsen_the_summary(self) -> None:
        self.fetch_returns(__version__)
        baseline = self.report()
        baseline_rows = [r for r in baseline["rows"] if r["item"] != "latest release"]
        expected = doctor.worst(r["state"] for r in baseline_rows)
        for setup in ("offline", "disabled"):
            with self.subTest(setup=setup):
                for path in Path(os.environ["XDG_CACHE_HOME"]).rglob("latest.json"):
                    path.unlink()
                if setup == "offline":
                    self.fetch_returns(None)
                else:
                    os.environ["PAPERSMITH_NO_UPDATE_CHECK"] = "1"
                report = self.report()
                row = self._release_row(report)
                self.assertNotIn(row["state"], ("warn", "fail"))
                self.assertIn("not checked", row["detail"])
                self.assertEqual(report["summary"]["state"], expected)

    def test_doctor_keeps_its_existing_framework_rows(self) -> None:
        self.fetch_returns(__version__)
        items = [row["item"] for row in self.report()["rows"] if row["area"] == "framework"]
        for item in ("installed CLI", "kit", "workspace", "drift", "migrations"):
            self.assertIn(item, items)
        self.assertEqual(items[0], "installed CLI")


class DashboardTests(unittest.TestCase):
    """The command center reads the cache the CLI writes; it never fetches."""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.cache_home = Path(holder.name)
        target = self.cache_home / "papersmith" / "latest.json"
        target.parent.mkdir(parents=True)
        target.write_text(json.dumps({"version": "99.0.0", "checked_at": 1.0}), encoding="utf-8")

    def notice(self, **extra):
        from skills._core.command_center import server
        env = {"XDG_CACHE_HOME": str(self.cache_home), "PAPERSMITH_CLI_VERSION": "0.87.0",
               "PAPERSMITH_UPGRADE_COMMAND": "pipx upgrade papersmith-ai", **extra}
        return server.update_notice(env)

    def test_newer_cached_release_feeds_the_badge(self) -> None:
        self.assertEqual(self.notice(), {"installed": "0.87.0", "latest": "99.0.0",
                                         "command": "pipx upgrade papersmith-ai",
                                         "workspace_command": "smith upgrade"})

    def test_no_badge_when_current_disabled_or_not_launched_by_smith_ui(self) -> None:
        self.assertIsNone(self.notice(PAPERSMITH_CLI_VERSION="99.0.0"))
        self.assertIsNone(self.notice(PAPERSMITH_NO_UPDATE_CHECK="1"))
        self.assertIsNone(self.notice(CI="true"))
        self.assertIsNone(self.notice(PAPERSMITH_CLI_VERSION=""))
        (self.cache_home / "papersmith" / "latest.json").write_text("{broken", encoding="utf-8")
        self.assertIsNone(self.notice())

    def test_ui_hands_the_server_its_version_and_upgrade_command(self) -> None:
        from papersmith.core import ui
        env = ui._child_env(Path(tempfile.gettempdir()))
        self.assertEqual(env["PAPERSMITH_CLI_VERSION"], __version__)
        self.assertEqual(env["PAPERSMITH_UPGRADE_COMMAND"], update_check.detect_channel().command)

    def test_badge_labels_exist_in_both_catalogues(self) -> None:
        static = Path(__file__).resolve().parent.parent / "skills" / "_core" / "command_center" / "static"
        for lang in ("en", "es"):
            text = (static / "i18n" / f"{lang}.js").read_text(encoding="utf-8")
            for key in ("update.badge", "update.title"):
                self.assertIn(f'"{key}"', text)
        self.assertIn('id="updateBadge"', (static / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
