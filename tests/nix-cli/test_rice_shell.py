from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


SOURCE_ROOT = Path(
    os.environ.get(
        "RICE_MANAGER_SOURCE",
        str(Path(__file__).resolve().parents[2] / "modules" / "rice"),
    )
)
SPEC = importlib.util.spec_from_file_location("rice_shell", SOURCE_ROOT / "rice-shell.py")
assert SPEC and SPEC.loader
rice_shell = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rice_shell)


class IsolatedStartupTests(unittest.TestCase):
    def test_isolated_start_never_queries_other_desktops(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {
            "QUICKINTOSH_ISOLATED": "1", "RICE_SHELL_STATE_DIR": tmp,
        }):
            router = importlib.util.module_from_spec(SPEC)
            SPEC.loader.exec_module(router)
            with mock.patch.object(router, "manifest", return_value={"default": "noctalia"}), \
                 mock.patch.object(router, "is_running", side_effect=AssertionError("foreign shell")), \
                 mock.patch.object(router, "start_shell") as start:
                self.assertEqual(router.ensure_running(), "quickintosh")
                start.assert_called_once_with("quickintosh")
                self.assertEqual(router.VALID_SHELLS, ("quickintosh",))


class DirectKeyTests(unittest.TestCase):
    """Volume and brightness keys skip the launcher and this program."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for name in ("wpctl", "brightnessctl", "ddcutil"):
            path = self.root / name
            path.write_text(f'#!/bin/sh\necho "{name} $*" >>"{self.root}/log"\n')
            path.chmod(0o700)

    def capabilities(self, isolated="1", path=None):
        environment = dict(os.environ, QUICKINTOSH_ISOLATED=isolated, RICE_SHELL_STATE_DIR=str(self.root / "state"),
                           RICE_SHELL_MANIFEST=str(self.root / "shells.json"),
                           PATH=f"{path or self.root}:{os.environ['PATH']}")
        (self.root / "shells.json").write_text('{"default":"quickintosh","shells":{}}')
        return subprocess.run([sys.executable, str(SOURCE_ROOT / "rice-shell.py"), "capabilities", "--lua"],
                              env=environment, capture_output=True, text=True, check=True).stdout

    def press(self, action):
        """Run the production binding code and then the command Hyprland would receive."""
        source = (SOURCE_ROOT.parent / "hyprland-lua/hyprland.lua").read_text()
        binding = source[source.index("local function riceAction"):source.index("local capabilities =")]
        binding += source[source.index("local function shellBind"):source.index("-- The shared binding value")]
        command = subprocess.run(["lua", "-"], text=True, capture_output=True, check=True, input=f"""
local rice = "{self.root}/rice-shell"
local hl = {{dsp={{exec_cmd=function(command) return command end}}}}
local configurableBind = function(_, command) print(command) end
{binding}
shellActions = load([==[{self.capabilities()}]==])()
shellBind("key", "{action}", {{}})""").stdout.strip()
        (self.root / "rice-shell").write_text(f'#!/bin/sh\necho "rice-shell $*" >>"{self.root}/log"\n')
        (self.root / "rice-shell").chmod(0o700)
        (self.root / "log").unlink(missing_ok=True)
        subprocess.run(["/bin/sh", "-c", command], check=True, env={"PATH": os.environ["PATH"]})
        return (self.root / "log").read_text().splitlines()

    @unittest.skipUnless(shutil.which("lua"), "lua required")
    def test_volume_key_runs_only_the_mixer(self):
        self.assertEqual(self.press("volume-up"), ["wpctl set-volume --limit 1.5 @DEFAULT_AUDIO_SINK@ 5%+"])
        self.assertEqual(self.press("volume-down"), ["wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"])
        self.assertEqual(self.press("volume-mute"), ["wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"])

    @unittest.skipUnless(shutil.which("lua"), "lua required")
    def test_other_keys_keep_their_route(self):
        self.assertEqual(self.press("launcher"), ["rice-shell action launcher"])

    @unittest.skipUnless(shutil.which("lua"), "lua required")
    def test_removed_program_falls_back_to_the_old_route(self):
        capabilities = self.capabilities()
        self.capabilities = lambda: capabilities
        (self.root / "wpctl").unlink()
        self.assertEqual(self.press("volume-up"), ["rice-shell action volume-up"])

    def test_brightness_finds_its_tools_without_the_wrapper(self):
        command = self.capabilities().split('["brightness-up"]=', 1)[1].split('",["', 1)[0]
        self.assertIn(str(self.root), command)
        self.assertIn("brightness.py change 5", command)
        # Both the interpreter and the script may go away with an old version.
        self.assertIn(f"[ -e {Path(sys.executable)} ] && [ -e ", command)

    def test_other_desktops_still_decide_at_press_time(self):
        self.assertNotIn("wpctl", self.capabilities(isolated="0"))


class RiceShellLegacyActionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        state = Path(self.temporary.name)
        self.patches = [
            mock.patch.object(rice_shell, "STATE_DIR", state),
            mock.patch.object(rice_shell, "LOCK_FILE", state / "shell.lock"),
            mock.patch.object(rice_shell, "selected", return_value="noctalia-legacy"),
            mock.patch.object(rice_shell, "is_running", return_value=True),
        ]
        for patch in self.patches:
            patch.start()
            self.addCleanup(patch.stop)

    def test_legacy_plugin_actions_use_their_native_ipc(self):
        expected = {
            "clipboard": ["noctalia-legacy", "ipc", "call", "plugin:clipboard", "toggle"],
            "keybinds": ["noctalia-legacy", "ipc", "call", "plugin:keybind-cheatsheet", "toggle"],
            "screenshot-region": [
                "noctalia-legacy", "ipc", "call", "plugin:screen-toolkit", "choose"
            ],
            "ocr": ["noctalia-legacy", "ipc", "call", "plugin:screen-toolkit", "ocr"],
            "lens": ["noctalia-legacy", "ipc", "call", "plugin:screen-toolkit", "lens"],
        }

        for action, command in expected.items():
            with self.subTest(action=action), mock.patch.object(rice_shell, "run") as runner:
                rice_shell.action(action)
                runner.assert_called_once_with(command, check=True, timeout=10)


class DefaultBrowserTests(unittest.TestCase):
    def test_uses_configured_desktop_entry_without_url_placeholders(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            apps=Path(tmp)/'applications';apps.mkdir()
            (apps/'browser.desktop').write_text('[Desktop Entry]\nName=My browser\nExec="/opt/My Browser/browser" %U\n')
            with mock.patch.dict(os.environ,{'XDG_DATA_HOME':tmp}), mock.patch.object(rice_shell,'run',return_value=subprocess.CompletedProcess([],0,'browser.desktop\n','')), mock.patch.object(rice_shell.subprocess,'Popen') as launch:
                rice_shell.open_default_browser()
                self.assertEqual(launch.call_args.args[0],['/opt/My Browser/browser'])
                self.assertTrue(launch.call_args.kwargs['start_new_session'])


class StartupRouterTests(unittest.TestCase):
    def test_hyprland_start_uses_same_selected_router_as_keybinds(self):
        config=(SOURCE_ROOT.parent/'hyprland-lua/hyprland.lua').read_text()
        self.assertIn('hl.exec_cmd(rice .. " start")',config)
        self.assertNotIn('hl.exec_cmd("/run/current-system/sw/bin/rice-shell start")',config)


class SettingsRiceRestorationTests(unittest.TestCase):
    def test_only_owned_settings_are_closed_on_leave(self):
        processes=[(123,'quickshell','qs -p /nix/store/abc-quickintosh-source-1/settings.qml'),(124,'quickshell','qs -p /other/settings.qml')]
        with mock.patch.object(rice_shell, "is_running", return_value=False), mock.patch.object(rice_shell, "shell_pids", return_value=[]), mock.patch.object(rice_shell, "processes", return_value=processes), mock.patch.object(rice_shell, "run"), mock.patch.object(rice_shell, "terminate_pids") as stop:
            rice_shell.stop_shell("quickintosh")
            stop.assert_called_once_with([123])

    def test_settings_restored_before_desktop_profile_on_leave(self):
        with mock.patch.object(rice_shell,'managed_quickintosh',return_value=False), mock.patch.object(rice_shell, "is_running", return_value=False), mock.patch.object(rice_shell, "shell_pids", return_value=[]), mock.patch.object(rice_shell, "processes", return_value=[]), mock.patch.object(rice_shell, "run") as run:
            rice_shell.stop_shell("quickintosh")
            self.assertEqual([call.args[0] for call in run.call_args_list], [["quickintosh", "settings-restore"], ["quickintosh-desktop-profile", "leave"]])


class ShellIsolationTests(unittest.TestCase):
    def test_all_native_actions_dispatch_only_to_the_selected_shell(self):
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(rice_shell, "STATE_DIR", Path(folder)), mock.patch.object(rice_shell, "LOCK_FILE", Path(folder) / "lock"), mock.patch.object(rice_shell, "is_running", return_value=True), mock.patch.object(rice_shell, "ensure_running", side_effect=AssertionError("keybind changed lifecycle")), mock.patch.object(rice_shell, "start_shell", side_effect=AssertionError("keybind started shell")), mock.patch.object(rice_shell, "stop_shell", side_effect=AssertionError("keybind stopped shell")):
                for shell, actions in rice_shell.ACTION_TABLES.items():
                    for name, command in actions.items():
                        with self.subTest(shell=shell, action=name), mock.patch.object(rice_shell, "selected", return_value=shell), mock.patch.object(rice_shell, "run") as runner:
                            rice_shell.action(name)
                            self.assertEqual(runner.call_args.args[0], command)

    def test_unsupported_actions_do_not_start_a_shell(self):
        with mock.patch.object(rice_shell, "selected", return_value="quickintosh"), mock.patch.object(rice_shell, "ensure_running") as ensure, mock.patch.object(rice_shell, "run") as runner:
            with self.assertRaises(rice_shell.RiceError):
                rice_shell.action("nonexistent-action")
            ensure.assert_not_called()
            runner.assert_not_called()

    def test_shortcuts_do_not_restart_a_stopped_shell(self):
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(rice_shell, "STATE_DIR", Path(folder)), mock.patch.object(rice_shell, "LOCK_FILE", Path(folder) / "lock"), mock.patch.object(rice_shell, "selected", return_value="noctalia-legacy"), mock.patch.object(rice_shell, "is_running", return_value=False), mock.patch.object(rice_shell, "run") as runner:
                rice_shell.action("launcher")
                runner.assert_not_called()

    def test_shortcuts_pressed_during_a_switch_are_discarded(self):
        import fcntl
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "lock"
            with path.open("a+") as lifecycle_lock:
                fcntl.flock(lifecycle_lock, fcntl.LOCK_EX)
                with mock.patch.object(rice_shell, "STATE_DIR", Path(folder)), mock.patch.object(rice_shell, "LOCK_FILE", path), mock.patch.object(rice_shell, "selected", return_value="quickintosh"), mock.patch.object(rice_shell, "run") as runner:
                    rice_shell.action("launcher")
                    runner.assert_not_called()

    def test_zombie_processes_are_not_running_desktops(self):
        import subprocess
        output = "21001 Z .noctalia-wrapp [noctalia] <defunct>\n21002 Sl .noctalia-wrapp /bin/noctalia --daemon\n"
        with mock.patch.object(rice_shell, "run", return_value=subprocess.CompletedProcess([], 0, output, "")):
            self.assertEqual(rice_shell.processes(), [(21002, ".noctalia-wrapp", "/bin/noctalia --daemon")])

    def test_failed_stop_restores_the_previously_selected_shell(self):
        with mock.patch.object(rice_shell, "selected", return_value="noctalia-legacy"), mock.patch.object(rice_shell, "stop_all", side_effect=rice_shell.RiceError("stop failed")), mock.patch.object(rice_shell, "set_selected") as select, mock.patch.object(rice_shell, "stop_shell"), mock.patch.object(rice_shell, "start_shell") as start, mock.patch.object(rice_shell, "reload_hyprland"):
            with self.assertRaises(rice_shell.RiceError):
                rice_shell.switch_shell("quickintosh")
            select.assert_called_once_with("noctalia-legacy")
            start.assert_called_once_with("noctalia-legacy")

    def test_concurrent_ipc_clients_are_not_desktop_instances(self):
        import subprocess
        rows = [(21001, ".quickshell-wra", "/bin/quickshell -p /store/quickintosh/shell.qml list -j"),
                (21002, ".quickshell-wra", "/bin/quickshell -p /store/caelestia/shell.qml ipc show"),
                (21003, ".quickshell-wra", "/bin/quickshell -p /store/noctalia-shell/shell.qml log"),
                (21004, ".noctalia-wrapp", "/bin/.noctalia-wrapped msg status")]
        with mock.patch.object(rice_shell, "run", return_value=subprocess.CompletedProcess([], 1, "", "")), mock.patch.object(rice_shell, "processes", return_value=rows):
            for shell in rice_shell.VALID_SHELLS:
                self.assertEqual(rice_shell.shell_pids(shell), [], shell)

    def test_detects_old_and_new_generations_without_counting_settings(self):
        import subprocess
        output = '[{"pid":12,"config_path":"/nix/store/old-quickintosh-source/shell.qml"},{"pid":13,"config_path":"/nix/store/new-quickintosh-source/shell.qml"},{"pid":14,"config_path":"/nix/store/old-quickintosh-source/settings.qml"}]'
        with mock.patch.object(rice_shell, "run", return_value=subprocess.CompletedProcess([], 0, output, "")) as run:
            self.assertEqual(rice_shell.shell_pids("quickintosh"), [12, 13])
            run.assert_called_once_with(["quickintosh", "list", "--all", "-j"], capture=True, timeout=2)

    def test_legacy_inventory_avoids_wrapper_config_selection_conflict(self):
        import subprocess
        output = '[{"pid":12,"config_path":"/nix/store/noctalia/share/noctalia-shell/shell.qml"}]'
        with mock.patch.object(rice_shell, "run", return_value=subprocess.CompletedProcess([], 0, output, "")) as run:
            self.assertEqual(rice_shell.shell_pids("noctalia-legacy"), [12])
            run.assert_called_once_with(["quickintosh", "list", "--all", "-j"], capture=True, timeout=2)

    def test_process_listing_filters_other_quickshell_instances(self):
        import subprocess
        output = '[{"pid":12,"config_path":"/nix/store/noctalia/share/noctalia-shell/shell.qml"},{"pid":13,"config_path":"/nix/store/quickintosh-source/shell.qml"},{"pid":14,"config_path":"/nix/store/caelestia-shell/shell.qml"}]'
        with mock.patch.object(rice_shell, "run", return_value=subprocess.CompletedProcess([], 0, output, "")):
            self.assertEqual(rice_shell.shell_pids("noctalia-legacy"), [12])
            self.assertEqual(rice_shell.shell_pids("quickintosh"), [13])
            self.assertEqual(rice_shell.shell_pids("caelestia"), [14])

class EqshIntegrationTests(unittest.TestCase):
    def test_registry_separates_eqsh_from_other_shells(self):
        import subprocess
        output = '[{"pid":31,"config_path":"/nix/store/old-eqsh-source/shell.qml"},{"pid":32,"config_path":"/nix/store/new-eqsh-source/shell.qml"},{"pid":33,"config_path":"/nix/store/quickintosh-source/shell.qml"}]'
        with mock.patch.object(rice_shell, "run", return_value=subprocess.CompletedProcess([], 0, output, "")):
            self.assertEqual(rice_shell.shell_pids("eqsh"), [31, 32])
            self.assertEqual(rice_shell.shell_pids("quickintosh"), [33])

    def test_eqsh_uses_its_own_ipc_status(self):
        import subprocess
        with mock.patch.object(rice_shell, "is_running", return_value=True), mock.patch.object(rice_shell, "run", return_value=subprocess.CompletedProcess([], 0, "ready", "")) as run:
            self.assertTrue(rice_shell.is_ready("eqsh"))
            run.assert_called_once_with(["eqsh", "ipc", "call", "rice", "status"], capture=True, timeout=2)

    def test_eqsh_has_no_legacy_profiles_or_quickintosh_switcher(self):
        capabilities = rice_shell.supported_actions("eqsh")
        self.assertTrue({"launchpad", "spotlight", "ai", "notch-active", "notch-info"} <= capabilities)
        self.assertNotIn("profiles", capabilities)
        self.assertNotIn("switcher-next", capabilities)
        for shell in rice_shell.VALID_SHELLS:
            if shell != "eqsh":
                self.assertNotIn("notch-active", rice_shell.supported_actions(shell))

class RiceShellProcessCacheTests(unittest.TestCase):
    def test_directory_launch_and_ipc_clients(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "abc-quickintosh-source-test"
            config.mkdir()
            (config / "shell.qml").touch()
            args = ["quickshell", "-p", str(config), "--no-duplicate"]
            self.assertEqual(rice_shell.desktop_config(args), config)
            for arg in ("ipc", "kill", "list", "log"):
                self.assertIsNone(rice_shell.desktop_config(args + [arg]))
            (config / "shell.qml").unlink()
            self.assertIsNone(rice_shell.desktop_config(args))

    def test_calculator_and_settings_never_validate_as_cached_shell(self):
        for name in ('calculator.qml','settings.qml'):
            with self.subTest(name=name), mock.patch.object(Path,'read_bytes',return_value=b'qs\0-p\0/nix/store/abc-quickintosh-source-1/'+name.encode()+b'\0'):
                with self.assertRaises(ValueError):rice_shell.quickintosh_process_stamp(123)

    def test_intentional_stop_disables_service_recovery_first(self):
        with mock.patch.object(rice_shell,'managed_quickintosh',return_value=True), mock.patch.object(rice_shell,'is_running',return_value=False), mock.patch.object(rice_shell,'shell_pids',return_value=[]), mock.patch.object(rice_shell,'run') as run:
            rice_shell.stop_shell('quickintosh',leaving=False)
            run.assert_called_once_with(['systemctl','--user','stop','quickintosh-session.service'],check=True,timeout=20)

    def test_live_process_avoids_relaunching_registry_for_each_shortcut(self):
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(rice_shell, 'STATE_DIR', Path(folder)), \
                mock.patch.object(rice_shell, 'quickintosh_process_stamp', return_value='start-1'), \
                mock.patch.object(rice_shell, 'shell_pids', return_value=[123]) as registry:
            self.assertTrue(rice_shell.is_running('quickintosh'))
            self.assertTrue(rice_shell.is_running('quickintosh'))
            registry.assert_called_once_with('quickintosh')

    def test_reused_pid_or_exited_shell_does_not_pass_cached_check(self):
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(rice_shell, 'STATE_DIR', Path(folder)), \
                mock.patch.object(rice_shell, 'quickintosh_process_stamp', return_value='start-2'), \
                mock.patch.object(rice_shell, 'shell_pids', return_value=[]):
            (Path(folder) / 'quickintosh-process.json').write_text('{"pid":123,"start":"start-1"}')
            self.assertFalse(rice_shell.is_running('quickintosh'))




class ReloadLifecycleTests(unittest.TestCase):
    def test_reload_pressed_during_lifecycle_work_is_discarded(self):
        import fcntl
        with tempfile.TemporaryDirectory() as folder:
            lockfile=Path(folder)/'lock'
            with lockfile.open('a+') as held:
                fcntl.flock(held,fcntl.LOCK_EX)
                with mock.patch.object(rice_shell,'STATE_DIR',Path(folder)),mock.patch.object(rice_shell,'LOCK_FILE',lockfile),mock.patch.object(rice_shell,'reload_shell') as reload_:
                    self.assertEqual(rice_shell.main(['reload']),0)
                    reload_.assert_not_called()

    def test_reload_uses_only_ipc_no_stop_scan_or_profile(self):
        import subprocess
        with mock.patch.object(rice_shell, 'run', return_value=subprocess.CompletedProcess([],0,'','')) as run, mock.patch.object(rice_shell,'is_running') as running, mock.patch.object(rice_shell,'start_shell') as start, mock.patch.object(rice_shell,'stop_shell') as stop:
            rice_shell.reload_shell('quickintosh')
            run.assert_called_once_with(['quickintosh','ipc','call','rice','reload'],capture=True,timeout=30)
            running.assert_not_called();start.assert_not_called();stop.assert_not_called()

    def test_failed_reload_preserves_running_shell(self):
        import subprocess
        with mock.patch.object(rice_shell,'run',return_value=subprocess.CompletedProcess([],1,'','unknown target')), mock.patch.object(rice_shell,'is_running',return_value=True), mock.patch.object(rice_shell,'start_shell') as start, mock.patch.object(rice_shell,'stop_shell') as stop:
            with self.assertRaises(rice_shell.RiceError):rice_shell.reload_shell('quickintosh')
            start.assert_not_called();stop.assert_not_called()

    def test_reload_starts_absent_shell(self):
        import subprocess
        with mock.patch.object(rice_shell,'run',return_value=subprocess.CompletedProcess([],1,'','not running')), mock.patch.object(rice_shell,'is_running',return_value=False), mock.patch.object(rice_shell,'start_shell') as start:
            rice_shell.reload_shell('quickintosh');start.assert_called_once_with('quickintosh')

    def test_restart_does_not_stop_other_shells_or_restore_profile(self):
        with mock.patch.object(rice_shell,'managed_quickintosh',return_value=False), mock.patch.object(rice_shell,'stop_shell') as stop, mock.patch.object(rice_shell,'stop_all') as all_, mock.patch.object(rice_shell,'start_shell') as start:
            rice_shell.restart_shell('quickintosh')
            stop.assert_called_once_with('quickintosh',leaving=False);start.assert_called_once_with('quickintosh');all_.assert_not_called()

    def test_restarting_does_not_close_standalone_settings_or_leave_profile(self):
        with mock.patch.object(rice_shell,'managed_quickintosh',return_value=False), mock.patch.object(rice_shell,'is_running',return_value=False),mock.patch.object(rice_shell,'shell_pids',return_value=[]),mock.patch.object(rice_shell,'run') as run,mock.patch.object(rice_shell,'terminate_pids') as terminate:
            rice_shell.stop_shell('quickintosh',leaving=False)
            run.assert_not_called();terminate.assert_not_called()

    def test_cold_restart_does_not_disable_game_mode_or_wait_for_profile_restore(self):
        with mock.patch.object(rice_shell,'managed_quickintosh',return_value=False), mock.patch.object(rice_shell,'is_running',side_effect=[True,False,False]),mock.patch.object(rice_shell,'shell_pids',return_value=[]),mock.patch.object(rice_shell,'run') as run,mock.patch.object(rice_shell.time,'sleep') as sleep:
            rice_shell.stop_shell('quickintosh',leaving=False)
            run.assert_called_once_with(['quickintosh','kill'],capture=True,timeout=3)
            sleep.assert_not_called()

    def test_managed_restart_is_one_service_transaction(self):
        with mock.patch.object(rice_shell,'managed_quickintosh',return_value=True), mock.patch.object(rice_shell,'wait_until_ready',return_value=True), mock.patch.object(rice_shell,'close_stale_settings',create=True), mock.patch.object(rice_shell,'run') as run, mock.patch.object(rice_shell,'stop_shell') as stop:
            rice_shell.restart_shell('quickintosh')
            run.assert_called_once_with(['systemctl','--user','restart','quickintosh-session.service'],check=True,timeout=30)
            stop.assert_not_called()

    def test_toggle_round_trip_preserves_profile_and_other_apps(self):
        with mock.patch.object(rice_shell,'is_running',side_effect=[True,False]), mock.patch.object(rice_shell,'stop_shell') as stop, mock.patch.object(rice_shell,'start_shell') as start:
            rice_shell.toggle_shell('quickintosh')
            rice_shell.toggle_shell('quickintosh')
            stop.assert_called_once_with('quickintosh',leaving=False)
            start.assert_called_once_with('quickintosh')

    def test_managed_start_uses_service_launcher(self):
        import subprocess
        with mock.patch.object(rice_shell,'is_ready',return_value=False),mock.patch.object(rice_shell,'is_running',return_value=False),mock.patch.object(rice_shell,'managed_quickintosh',return_value=True),mock.patch.object(rice_shell,'wait_until_ready',return_value=True),mock.patch.object(rice_shell,'run',return_value=subprocess.CompletedProcess([],0,'','')) as run,mock.patch.object(rice_shell.subprocess,'Popen') as detached:
            rice_shell.start_shell('quickintosh')
            self.assertIn(mock.call(['systemctl','--user','start','quickintosh-session.service'],check=True,timeout=10),run.call_args_list)
            detached.assert_not_called()
            self.assertNotIn(mock.call(['quickintosh-desktop-profile','enter'],check=True),run.call_args_list)

class StaleSettingsTests(unittest.TestCase):
    """Settings stays warm across restarts, but only the running version is reachable."""
    OLD = '/nix/store/old-quickintosh-source-1'

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        source = Path(temporary.name)/'new-quickintosh-source-2'; source.mkdir(); (source/'shell.qml').touch()
        self.NEW = str(source)

    def close(self, *, settings, shells=None, clients=(), hyprctl=0, records=(), sessions=None):
        import json, subprocess
        rows = [(10+i, 'quickshell', f'/bin/quickshell -p {path} --no-duplicate') for i, path in enumerate(shells if shells is not None else [self.NEW])]
        rows += [(pid, 'quickshell', f'/bin/quickshell -p {path}/settings.qml {extra}') for pid, path, extra in settings]
        def run(command, **_):
            self.assertEqual(command, ['hyprctl', '-j', 'clients'])
            return subprocess.CompletedProcess(command, hyprctl, json.dumps([{'pid': pid} for pid in clients]), '')
        with tempfile.TemporaryDirectory() as state:
            folder = Path(state)/'quickintosh/window-controls'; folder.mkdir(parents=True)
            for index, pid in enumerate(records):
                (folder/f'{index}.json').write_text(json.dumps({'pid': pid}))
            environment = {'XDG_STATE_HOME': state, 'HYPRLAND_INSTANCE_SIGNATURE': 'mine'}
            with mock.patch.dict(os.environ, environment), mock.patch.object(rice_shell, 'processes', return_value=rows), \
                 mock.patch.object(rice_shell, 'run', side_effect=run), \
                 mock.patch.object(rice_shell, 'process_session', side_effect=lambda pid: (sessions or {}).get(pid, 'mine')), \
                 mock.patch.object(rice_shell, 'terminate_pids') as stop:
                rice_shell.close_stale_settings()
        return [pid for call in stop.call_args_list for pid in call.args[0]]

    def test_hidden_settings_of_an_earlier_version_is_closed(self):
        self.assertEqual(self.close(settings=[(50, self.OLD, ''), (51, self.NEW, '')]), [50])
        self.assertEqual(self.close(settings=[(50, self.OLD, '')], shells=[self.NEW+'/shell.qml']), [50])

    def test_current_settings_stays_warm(self):
        self.assertEqual(self.close(settings=[(51, self.NEW, '')]), [])

    def test_open_or_minimized_settings_is_never_closed(self):
        self.assertEqual(self.close(settings=[(50, self.OLD, '')], clients=[50]), [])
        self.assertEqual(self.close(settings=[(50, self.OLD, '')], records=[50]), [])

    def test_other_sessions_programs_and_clients_are_left_alone(self):
        self.assertEqual(self.close(settings=[(50, self.OLD, '')], sessions={50: 'another'}), [])
        self.assertEqual(self.close(settings=[(50, self.OLD, '')], sessions={50: None}), [])
        self.assertEqual(self.close(settings=[(50, '/home/me/other', ''), (52, self.OLD, 'ipc call settingsWindow open general')]), [])

    def test_unknown_window_state_closes_nothing(self):
        self.assertEqual(self.close(settings=[(50, self.OLD, '')], hyprctl=1), [])
        self.assertEqual(self.close(settings=[(50, self.OLD, '')], shells=[]), [])

    def test_closing_the_window_later_also_cleans_up(self):
        # An update can arrive while Settings is open, which keeps it alive.
        with tempfile.TemporaryDirectory() as state, mock.patch.object(rice_shell, 'STATE_DIR', Path(state)), \
             mock.patch.object(rice_shell, 'LOCK_FILE', Path(state)/'lock'), mock.patch.object(rice_shell, 'close_stale_settings') as close:
            self.assertEqual(rice_shell.main(['settings-closed']), 0)
        close.assert_called_once_with()
        window = (SOURCE_ROOT.parent/'quickintosh/settings/SettingsRoot.qml').read_text()
        self.assertIn("['rice-shell','settings-closed']", window)

    def test_cleanup_failure_never_fails_a_start(self):
        with mock.patch.object(rice_shell, 'processes', side_effect=OSError('ps')):
            rice_shell.close_stale_settings()

    def test_session_is_read_from_the_process_itself(self):
        import subprocess, sys
        child = subprocess.Popen([sys.executable, '-c', 'import time;print(1,flush=True);time.sleep(20)'], stdout=subprocess.PIPE,
                                 env=dict(os.environ, HYPRLAND_INSTANCE_SIGNATURE='abc'))
        try:
            child.stdout.readline(); self.assertEqual(rice_shell.process_session(child.pid), 'abc')
        finally:
            child.kill(); child.wait(); child.stdout.close()
        self.assertIsNone(rice_shell.process_session(child.pid))

    def test_runs_after_every_successful_start_and_restart(self):
        import subprocess
        done = subprocess.CompletedProcess([], 0, '', '')
        for managed in (True, False):
            for function in (rice_shell.start_shell, rice_shell.restart_shell):
                with self.subTest(managed=managed, function=function.__name__), tempfile.TemporaryDirectory() as tmp, \
                     mock.patch.object(rice_shell, 'STATE_DIR', Path(tmp)), mock.patch.object(rice_shell, 'LOG_FILE', Path(tmp)/'log'), \
                     mock.patch.object(rice_shell, 'managed_quickintosh', return_value=managed), mock.patch.object(rice_shell, 'is_ready', return_value=False), \
                     mock.patch.object(rice_shell, 'is_running', return_value=False), mock.patch.object(rice_shell, 'shell_pids', return_value=[]), \
                     mock.patch.object(rice_shell, 'run', return_value=done), mock.patch.object(rice_shell.subprocess, 'Popen'), \
                     mock.patch.object(rice_shell, 'wait_until_ready', return_value=True) as ready, \
                     mock.patch.object(rice_shell, 'close_stale_settings', side_effect=lambda: self.assertTrue(ready.called)) as close:
                    function('quickintosh'); close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
