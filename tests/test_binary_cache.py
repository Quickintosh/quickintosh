"""Quickintosh binaries come from one Cachix cache, pinned per revision."""
from pathlib import Path
import importlib.util
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CACHE_URL = 'https://quickintosh.cachix.org'
CACHE_KEY = 'quickintosh.cachix.org-1:B04vWXj0jhmDGZ+w3MRFzVxnrEScH+x6uO9GyOlHp6A='
BUNDLE = '/nix/store/' + 'a'*32 + '-quickintosh-arch-bundle'
MESA = '/nix/store/' + 'b'*32 + '-nixGLIntel'
SETUP = '/nix/store/' + 'c'*32 + '-quickintosh-installer-setup'
WORKFLOW = ROOT/'.github/workflows/arch-cache.yml'


def text(path):
    return (ROOT/path).read_text()


class Consistency(unittest.TestCase):
    def test_every_entry_point_names_the_same_cache(self):
        for path in ('installer/install.sh.in', 'arch/update.py', 'arch/system-setup.sh',
                     'nix/module.nix', '.github/workflows/arch-cache.yml'):
            with self.subTest(path=path):
                source = text(path)
                if path.endswith('.yml'):
                    self.assertIn('name: quickintosh', source)
                    continue
                self.assertIn(CACHE_URL, source)
                self.assertIn(CACHE_KEY, source)

    def test_updater_exposes_the_cache_constants(self):
        spec = importlib.util.spec_from_file_location('quickintosh_update_cache', ROOT/'arch/update.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.CACHE_URL, CACHE_URL)
        self.assertEqual(module.CACHE_KEY, CACHE_KEY)

    def test_flat_release_cache_is_retired(self):
        self.assertFalse((ROOT/'installer/cache.sh').exists())
        for path in ('flake.nix', 'installer/render.sh', 'installer/install.sh.in', '.github/workflows/arch-cache.yml'):
            with self.subTest(path=path):
                self.assertNotRegex(text(path), r'archCachePaths|archLegacySources|@CACHE_PATHS@|@CACHE_KEY@|cache\.sh')
        self.assertNotIn('9a8c513756e5314cf61fac407e35270c3b39e5f8', text('installer/install.sh.in'))

    def test_flake_pins_the_installable_outputs(self):
        flake = text('flake.nix')
        self.assertRegex(flake, r'archOutputs\s*=')
        self.assertRegex(flake, r'\banima\s*=')
        outputs = flake[flake.index('archOutputs'):]
        self.assertRegex(outputs, r'bundle\s*=')
        self.assertRegex(outputs, r'"arch-mesa"\s*=')

    def test_nixos_module_trusts_the_cache(self):
        module = text('nix/module.nix')
        self.assertIn('extra-substituters', module)
        self.assertIn('extra-trusted-public-keys', module)


class Workflow(unittest.TestCase):
    def setUp(self):
        self.source = WORKFLOW.read_text()

    def test_every_push_to_main_publishes_a_cache(self):
        triggers = self.source.split('\njobs:')[0]
        self.assertRegex(triggers, r'push:\s*\n\s*branches:\s*\[\s*main\s*\]')
        self.assertIn('workflow_dispatch', triggers)

    def test_uploads_to_cachix_without_discord(self):
        self.assertIn('cachix/cachix-action@', self.source)
        self.assertIn('secrets.CACHIX_AUTH_TOKEN', self.source)
        self.assertRegex(self.source, r'pushFilter:.*discord')
        builds = '\n'.join(line for line in self.source.splitlines() if 'nix build' in line or 'targets=' in line)
        self.assertNotIn('discord', builds)

    def test_push_filter_spares_quickintosh_integrations(self):
        filters = re.findall(r"pushFilter:\s*'([^']+)'", self.source)
        self.assertTrue(filters)
        for pattern in filters:
            with self.subTest(pattern=pattern):
                for name in ('discord-0.0.120', 'discord-ptb-0.0.170', 'discord-canary-0.0.800',
                             'discord-development-0.0.90'):
                    self.assertRegex('/nix/store/' + 'a'*32 + '-' + name, pattern)
                for name in ('quickintosh-discord-install', 'quickintosh-arch-bundle', 'hyprland-0.57'):
                    self.assertNotRegex('/nix/store/' + 'a'*32 + '-' + name, pattern)

    def test_builds_the_complete_bundle(self):
        for target in ('.#arch', '.#arch-mesa', '.#arch-finder', '.#anima'):
            with self.subTest(target=target):
                self.assertRegex(self.source, re.escape(target) + r'(?![\w-])')

    def test_release_carries_the_pinned_installer(self):
        self.assertIn('CACHE_OUTPUTS=1', self.source)
        self.assertIn('outputs.json', self.source)
        self.assertIn('install.sh', self.source)
        self.assertIn('gh release create', self.source)

    def test_release_waits_for_an_upload_credential(self):
        release = self.source[self.source.index('\n  release:'):]
        self.assertRegex(release, r"if:.*upload.*== 'true'")


class Render(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)/'repo'
        (self.repo/'installer').mkdir(parents=True)
        for name in ('install.sh.in', 'render.sh'):
            shutil.copy2(ROOT/'installer'/name, self.repo/'installer'/name)
        tools = Path(tmp.name)/'bin'
        tools.mkdir()
        nix = tools/'nix'
        nix.write_text('#!/bin/sh\necho "$@" >>"$NIX_CALLS"\nprintf %s "$NIX_OUTPUT"\n')
        nix.chmod(0o700)
        self.calls = Path(tmp.name)/'calls'
        self.env = dict(os.environ, PATH=str(tools)+os.pathsep+os.environ['PATH'], NIX_CALLS=str(self.calls),
                        NIX_OUTPUT=json.dumps({'arch-mesa': MESA, 'bundle': BUNDLE, 'installer-setup': SETUP}),
                        GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
        self.env.pop('CACHE_OUTPUTS', None)
        for command in (['init', '-q'], ['add', '.'], ['commit', '-qm', 'x']):
            subprocess.run(['git', *command], cwd=self.repo, env=self.env, check=True)
        self.revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=self.repo, text=True).strip()

    def render(self, **env):
        return subprocess.run(['bash', 'installer/render.sh'], cwd=self.repo, env=dict(self.env, **env),
                              capture_output=True, text=True)

    def test_pins_the_bundle_and_mesa(self):
        result = self.render(CACHE_OUTPUTS='1')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("bundle_path='" + BUNDLE + "'", result.stdout)
        self.assertIn("mesa_path='" + MESA + "'", result.stdout)
        self.assertIn("setup_path='" + SETUP + "'", result.stdout)
        self.assertIn("revision='" + self.revision + "'", result.stdout)
        self.assertNotRegex(result.stdout, r'@[A-Z_]+@')
        self.assertIn('eval --json --no-write-lock-file .#archOutputs', self.calls.read_text())
        subprocess.run(['bash', '-n'], input=result.stdout, text=True, check=True)

    def test_unpinned_without_outputs(self):
        result = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("bundle_path=''", result.stdout)
        self.assertIn("mesa_path=''", result.stdout)
        self.assertNotRegex(result.stdout, r'@[A-Z_]+@')
        self.assertFalse(self.calls.exists())

    def test_rejects_unexpected_outputs(self):
        for output in ({'bundle': '/nix/store/short-quickintosh-arch-bundle', 'arch-mesa': MESA},
                       {'bundle': BUNDLE + "'; rm -rf ~; '", 'arch-mesa': MESA},
                       {'bundle': BUNDLE}):
            with self.subTest(output=output):
                result = self.render(CACHE_OUTPUTS='1', NIX_OUTPUT=json.dumps(output))
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, '')

    def test_refuses_a_dirty_tree_when_pinning(self):
        (self.repo/'installer/install.sh.in').write_text('changed')
        self.assertNotEqual(self.render(CACHE_OUTPUTS='1').returncode, 0)


if __name__ == '__main__':
    unittest.main()
