import json
import sys
import unittest
from pathlib import Path

import cli_commands
import cli_run


class CatalogTests(unittest.TestCase):
    def test_every_group_has_a_command(self):
        for group, _title in cli_commands.GROUPS:
            self.assertTrue(cli_commands.commands_in(group))

    def test_catalog_never_offers_debug_flags(self):
        for command in cli_commands.COMMANDS:
            self.assertNotIn("--debug-unsafe", command.argv)
            for field in command.fields:
                self.assertNotIn("debug", field.flag)

    def test_search_keeps_keyword_and_omits_blank_count(self):
        command = _command("search-all")
        args = cli_commands.build_args(command, {"--keyword": "美食", "--sort-type": "1"}, "run")
        self.assertEqual(args[:3], ["search", "all", "--keyword=美食"])
        self.assertIn("--sort-type=1", args)
        self.assertNotIn("--yes", args)
        self.assertFalse(any(item.startswith("--count") for item in args))

    def test_publish_confirms_and_preview_does_not(self):
        command = _command("video-publish")
        values = {"--title": "标题", "--file": r"C:\video.mp4", "--video-id": ""}
        self.assertIn("--yes", cli_commands.build_args(command, values, "run"))
        preview = cli_commands.build_args(command, values, "preview")
        self.assertIn("--dry-run", preview)
        self.assertNotIn("--yes", preview)
        self.assertTrue(cli_commands.needs_confirm(command, values, "run"))
        self.assertFalse(cli_commands.needs_confirm(command, values, "preview"))

    def test_publish_requires_a_file_or_uploaded_id(self):
        command = _command("video-publish")
        self.assertIn("视频", cli_commands.validate(command, {"--title": "标题"}, "run"))
        self.assertEqual(cli_commands.validate(command, {"--title": "标题", "--video-id": "abc"}, "run"), "")

    def test_login_uses_begin_and_complete(self):
        command = _command("auth-login")
        self.assertEqual(cli_commands.build_args(command, {}, "begin"), ["auth", "login", "--begin"])
        self.assertEqual(
            cli_commands.build_args(command, {"--force": "1"}, "begin"),
            ["auth", "login", "--begin", "--force"],
        )
        self.assertEqual(cli_commands.build_args(command, {}, "complete"), ["auth", "login", "--complete"])

    def test_update_checks_unless_the_box_is_cleared(self):
        command = _command("self-update")
        self.assertEqual(cli_commands.build_args(command, {"--check": "1"}, "run"), ["self", "update", "--check"])
        self.assertEqual(cli_commands.build_args(command, {"--check": "0"}, "run"), ["self", "update"])
        self.assertTrue(cli_commands.needs_confirm(command, {"--check": "0"}, "run"))
        self.assertFalse(cli_commands.needs_confirm(command, {"--check": "1"}, "run"))

    def test_profile_disables_automatic_generation(self):
        command = _command("avatar-create")
        args = cli_commands.build_args(command, {"--profile": "安静"}, "preview")
        self.assertIn("--async-generate-profile=false", args)
        self.assertIn("--profile=安静", args)
        self.assertIn("--dry-run", args)

    def test_runtime_switch_always_sends_the_service_choice(self):
        command = _command("avatar-biz-runtime-update")
        args = cli_commands.build_args(
            command,
            {"--biz-id": "comment", "--is-douyin-cli-external-biz-id": "false"},
            "run",
        )
        self.assertIn("--biz-id=comment", args)
        self.assertIn("--is-douyin-cli-external-biz-id=false", args)
        self.assertIn("--yes", args)

    def test_voice_file_is_passed_as_a_file_reference(self):
        command = _command("avatar-voice-create")
        args = cli_commands.build_args(
            command,
            {"--audio-data": r"C:\voice.m4a", "--audio-format": "wav", "--audio-text": ""},
            "preview",
        )
        self.assertIn(r"--audio-data=@C:\voice.m4a", args)
        self.assertIn("--audio-format=wav", args)

    def test_agreement_requires_the_checkbox(self):
        command = _command("avatar-agreement-confirm")
        self.assertIn("勾选", cli_commands.validate(command, {"--agreed": "0"}, "run"))

    def test_redact_hides_tokens_in_json_and_text(self):
        hidden = cli_run.redact('{"ok": true, "access_token": "secret-value"}')
        self.assertIn("已隐藏", hidden)
        self.assertNotIn("secret-value", hidden)
        text = cli_run.redact('{"refresh_token": "secret-value"} trailing')
        self.assertNotIn("secret-value", text)

    def test_run_command_hides_token_from_a_local_process(self):
        script = "import json; print(json.dumps({'ok': True, 'access_token': 'secret-value'}))"
        code, text = cli_run.run_command(Path(sys.executable), ["-c", script], 15, cli_run.Cancel())
        self.assertEqual(code, 0)
        self.assertNotIn("secret-value", text)
        self.assertEqual(json.loads(text)["access_token"], "已隐藏")

    def test_qr_image_path_is_read_from_beside_the_text_drawing(self):
        drawing = "█▀▄\n▀█▀\n"
        payload = json.dumps({"ok": True, "data": {"qr_image_path": r"C:\Temp\douyin-login-1.png"}})
        self.assertEqual(cli_run.qr_image_path(drawing + payload), r"C:\Temp\douyin-login-1.png")
        self.assertEqual(cli_run.qr_image_path(payload), r"C:\Temp\douyin-login-1.png")

    def test_run_command_rejects_credential_debug(self):
        with self.assertRaises(RuntimeError):
            cli_run.run_command(Path(sys.executable), ["--debug-unsafe"], 5, cli_run.Cancel())


def _command(command_id: str) -> cli_commands.Command:
    for command in cli_commands.COMMANDS:
        if command.id == command_id:
            return command
    raise AssertionError(command_id)


if __name__ == "__main__":
    unittest.main()
