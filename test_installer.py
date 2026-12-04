import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import installer


VERSION_STUB = """#!/bin/sh
[ "$1" = --version ] || exit 8
echo 'douyin-open-cli version 1.2.3'
"""


def write_program(path, source):
    path.write_text(source, encoding="utf-8")
    path.chmod(0o755)


@unittest.skipIf(os.name == "nt", "POSIX installer fixtures")
class InstallerTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory(prefix="douyin-client-test-")
        self.addCleanup(root.cleanup)
        home = Path(root.name)
        self.bin = home / "fake commands"
        self.bin.mkdir()
        self.cli = home / ".local" / "bin" / "douyin-open-cli"
        self.cli.parent.mkdir(parents=True)
        self.log = home / "download.txt"
        self.script = home / "fixture.sh"
        self.temp = home / "temp"
        self.temp.mkdir()
        env = patch.dict(os.environ, {
            "HOME": str(home), "PATH": str(self.bin),
            "FIXTURE": str(self.script), "FIXTURE_LOG": str(self.log),
        }, clear=True)
        env.start()
        self.addCleanup(env.stop)
        tmp = patch.object(tempfile, "tempdir", str(self.temp))
        tmp.start()
        self.addCleanup(tmp.stop)
        write_program(self.bin / "curl", """#!/bin/sh
printf '%s\n' "$@" > "$FIXTURE_LOG"
while [ "$#" -gt 1 ]; do
    if [ "$1" = --output ]; then /bin/cp "$FIXTURE" "$2"; exit $?; fi
    shift
done
exit 2
""")
        self.phases = []

    def run_setup(self):
        self.phases.clear()
        return installer.ensure_cli(self.phases.append)

    def test_existing_default_installation_skips_download(self):
        write_program(self.cli, VERSION_STUB)
        self.assertEqual(self.run_setup(), installer.SetupResult("skipped", "1.2.3", self.cli))
        self.assertEqual(self.phases, ["checking"])
        self.assertFalse(self.log.exists())

    def test_existing_path_installation_skips_download(self):
        candidate = self.bin / self.cli.name
        write_program(candidate, VERSION_STUB)
        self.assertEqual(self.run_setup(), installer.SetupResult("skipped", "1.2.3", candidate))
        self.assertFalse(self.log.exists())

    def test_unreadable_path_does_not_hide_valid_default(self):
        loop = self.bin / "loop"
        loop.symlink_to("loop")
        os.environ["PATH"] = os.pathsep.join([str(loop), str(self.bin)])
        write_program(self.cli, VERSION_STUB)
        self.assertEqual(self.run_setup().state, "skipped")
        self.assertFalse(self.log.exists())

    def test_install_verify_and_skip_on_second_run(self):
        self.script.write_text(
            '[ "$1" = --base-url ] || exit 2\n'
            f'[ "$2" = "{installer.RELEASE_URL}" ] || exit 2\n'
            'cli="$HOME/.local/bin/douyin-open-cli"\n'
            "/bin/cat > \"$cli\" <<'CLI'\n" + VERSION_STUB +
            'CLI\n/bin/chmod 755 "$cli"\n', encoding="utf-8",
        )
        self.assertEqual(self.run_setup(), installer.SetupResult("installed", "1.2.3", self.cli))
        self.assertEqual(self.phases, ["checking", "downloading", "installing", "verifying"])
        self.assertIn(installer.RELEASE_URL + "/install.sh", self.log.read_text().splitlines())
        self.log.unlink()
        self.assertEqual(self.run_setup().state, "skipped")
        self.assertFalse(self.log.exists())
        self.assertEqual(list(self.temp.iterdir()), [])

    def test_broken_existing_binary_is_preserved(self):
        source = "#!/bin/sh\necho 'unexpected version: 1.2.3'\n"
        write_program(self.cli, source)
        with self.assertRaisesRegex(RuntimeError, "版本"):
            self.run_setup()
        self.assertEqual(self.cli.read_text(), source)
        self.assertFalse(self.log.exists())
        self.assertEqual(self.phases, ["checking"])

    def test_script_failure_reports_error_and_cleans_up(self):
        self.script.write_text("echo 'signature mismatch' >&2\nexit 9\n", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "signature mismatch"):
            self.run_setup()
        self.assertEqual(list(self.temp.iterdir()), [])
        self.assertEqual(self.phases, ["checking", "downloading", "installing"])

    def test_missing_binary_after_install_is_an_error(self):
        self.script.write_text("exit 0\n", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "未找到"):
            self.run_setup()
        self.assertEqual(list(self.temp.iterdir()), [])
        self.assertEqual(self.phases, ["checking", "downloading", "installing", "verifying"])


class WindowsInstallerTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "requires Windows filename validation")
    def test_malformed_path_entry_does_not_block_first_install(self):
        with tempfile.TemporaryDirectory() as root:
            malformed = str(Path(root) / "??" / "bin")
            with patch.dict(os.environ, {"PATH": malformed, "LOCALAPPDATA": root}):
                self.assertIsNone(installer._detect("skipped"))

    def test_windows_uses_official_script_and_user_path(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root) / "temp with spaces"
            directory.mkdir()
            with (patch.object(installer.sys, "platform", "win32"),
                  patch.dict(os.environ, {"SystemRoot": root, "LOCALAPPDATA": root, "PATH": ""}),
                  patch.object(installer, "_run") as run):
                phases = []
                installer._install(directory, phases.append)
                self.assertEqual(list(installer._candidates()), [
                    Path(root) / "douyin-open-cli" / "bin" / "douyin-open-cli.exe"
                ])
        download, install = run.call_args_list
        self.assertIn(installer.RELEASE_URL + "/install.ps1", download.args[1][-1])
        self.assertEqual(download.kwargs["env"]["DOUYIN_CLIENT_INSTALLER"], str(directory / "install.ps1"))
        args = install.args[1]
        self.assertEqual(args[0], Path(root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")
        self.assertEqual(args[args.index("-File"):], ["-File", directory / "install.ps1",
                                                     "-BaseUrl", installer.RELEASE_URL, "-AddToPath"])
        self.assertEqual(phases, ["downloading", "installing"])

    def test_remove_official_cli_deletes_recorded_files_only(self):
        with tempfile.TemporaryDirectory() as root_name:
            root = Path(root_name)
            local = root / "local"
            profile = root / "profile"
            bin_dir = local / "douyin-open-cli" / "bin"
            bin_dir.mkdir(parents=True)
            binary = bin_dir / "douyin-open-cli.exe"
            binary.write_bytes(b"cli")
            skill = profile / ".agents" / "skills" / "douyin-open-cli"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("skill", encoding="utf-8")
            (skill / ".douyin-open-cli-managed").write_text(
                "Managed by douyin-open-cli install.ps1\n", encoding="utf-8")
            other = profile / "keep.txt"
            other.write_text("keep", encoding="utf-8")
            receipt = {
                "schema_version": 1,
                "platform": "windows",
                "skills_dir": str(profile / ".agents" / "skills"),
            }
            (bin_dir / ".douyin-open-cli-install").write_text(json.dumps(receipt), encoding="utf-8")
            committed = []
            with (patch.object(installer.sys, "platform", "win32"),
                  patch.dict(os.environ, {"LOCALAPPDATA": str(local), "USERPROFILE": str(profile)}),
                  patch.object(installer, "_commit_user_path", committed.append)):
                result = installer.remove_official_cli()
            self.assertTrue(result.removed)
            self.assertFalse(binary.exists())
            self.assertFalse(skill.exists())
            self.assertFalse((bin_dir / ".douyin-open-cli-install").exists())
            self.assertEqual(other.read_text(encoding="utf-8"), "keep")
            self.assertEqual(committed, [bin_dir])

    def test_remove_official_cli_keeps_file_without_receipt(self):
        with tempfile.TemporaryDirectory() as root_name:
            local = Path(root_name)
            binary = local / "douyin-open-cli" / "bin" / "douyin-open-cli.exe"
            binary.parent.mkdir(parents=True)
            binary.write_bytes(b"cli")
            with (patch.object(installer.sys, "platform", "win32"),
                  patch.dict(os.environ, {"LOCALAPPDATA": str(local), "USERPROFILE": str(local)}),
                  patch.object(installer, "_commit_user_path", lambda _path: None)):
                result = installer.remove_official_cli()
            self.assertFalse(result.removed)
            self.assertTrue(binary.exists())

    def test_path_removal_drops_only_cli_directory(self):
        cli_dir = Path(r"C:\Users\me\AppData\Local\douyin-open-cli\bin")
        original = r"C:\Windows;C:\Users\me\AppData\Local\douyin-open-cli\bin;%USERPROFILE%\bin"
        updated = installer._path_without_cli_dir(original, cli_dir)
        self.assertEqual(updated, r"C:\Windows;%USERPROFILE%\bin")


if __name__ == "__main__":
    unittest.main()
