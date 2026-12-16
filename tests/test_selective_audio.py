"""Policy tests and an optional live test on a private PipeWire graph."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'modules/quickintosh/intelligence'))
import share_audio as audio


def stream(node, app, pid, capture=False, **props):
    return {'id': node, 'type': 'PipeWire:Interface:Node', 'info': {'props': {
        'media.class': 'Stream/Input/Audio' if capture else 'Stream/Output/Audio',
        'application.process.id': pid, 'application.name': app,
        'application.process.binary': app, **props}}}


class Policy(unittest.TestCase):
    def setUp(self):
        self.calls = [stream(1, 'Voice', 101, True), stream(2, 'Voice', 102, True)]
        self.destinations = audio.streams(self.calls)
        self.first, self.second = self.destinations

    def sources(self, *nodes):
        return audio.source_apps(audio.streams(self.calls + list(nodes)), self.destinations[self.first])

    def test_stable_capture_variants_ambiguity_and_login(self):
        def call(pid, variant='Discord'):
            return stream(pid, variant, pid, True, **{'media.name':'WebRTC'})
        first, = audio.captures(audio.streams([call(1)]))
        self.assertIn(first, audio.captures(audio.streams([call(2)])))
        calls = audio.captures(audio.streams([call(1),call(2),call(3,'Discord Canary'),
            stream(4,'discord_capture',4,True)]))
        self.assertEqual(len(calls), 2)
        self.assertTrue(calls[first]['ambiguous'])
        send = Mock()
        sends = {(first,'app:Music'):send}
        audio.sync_mixes([],calls,{}, {first:dict(mode='exclude')},sends)
        send.close.assert_called_once()
        mix = dict(apps={}, levels={})
        config = {first:dict(enabled=True, name='Discord', mode='add', add=mix, exclude=mix, master=1)}
        self.assertIn(first, audio.policies(config))
        self.assertEqual(audio.policies(audio.preferences(config)), {})

    def test_saved_extra_inputs_never_create_hidden_routes(self):
        sources = {'input:mic':{}}
        self.assertEqual(audio.desired_levels(sources, dict(mode='exclude')), {})
        for mode in ('add','exclude'):
            self.assertEqual(audio.desired_levels(sources, dict(mode=mode,keys=['input:mic'])), {})

    def test_group_and_resume_after_restart(self):
        def spotify(node, pid, name):
            return stream(node, name, pid, **{'application.id': 'com.spotify.Client'})
        initial = self.sources(spotify(3, 30, 'Spotify'), spotify(4, 40, 'Player'))
        key, = initial
        self.assertEqual(initial[key]['sources'], [3, 4])
        add = dict(mode='add', keys=[key], levels={key: .24})
        exclude = dict(mode='exclude', keys=[key])
        self.assertEqual(audio.desired_levels(self.sources(), add), {})
        restarted = self.sources(spotify(7, 70, 'Spotify'), stream(8, 'New', 80))
        self.assertEqual(audio.desired_levels(restarted, add), {key: .24})
        self.assertEqual(audio.desired_levels(restarted, exclude), {'app:New': .5})
        self.assertEqual(audio.desired_levels(restarted, {}), {})

    def test_exclude_never_loops_back_or_shares_filters(self):
        apps = self.sources(stream(3, 'Other', 101), stream(4, 'Voice', 400),
                            stream(5, 'Filter', 500, **{'media.role': 'filter'}),
                            stream(6, 'Virtual', 600, **{'node.virtual': True}),
                            stream(7, 'Loop', 700, **{'node.name': 'output.qi-send-example'}),
                            stream(8, 'Music', 800))
        self.assertEqual(audio.desired_levels(apps, {'mode': 'exclude'}), {'app:Music': .5})

    def test_quickshell_processes_share_one_identity(self):
        apps = self.sources(stream(5, '.quickshell-wrapped', 300),
                            stream(6, 'Quickshell', 400, **{'application.id': 'org.quickintosh.Settings'}),
                            stream(7, 'Sound', 500, **{'node.name': 'quickshell'}))
        shell, = apps.values()
        self.assertEqual((shell['name'], shell['app']), ('Quickintosh', 'org.quickintosh.Shell'))
        self.assertEqual(shell['sources'], [5, 6, 7])

    def test_master_scales_all_apps_without_changing_saved_gains(self):
        sources = self.sources(stream(3, 'Music', 30), stream(4, 'Video', 40), stream(5, 'New', 50))
        gains = {'app:Music': .8, 'app:Video': .2}
        config = dict(mode='add', master=.5, keys=list(gains), levels=gains)
        self.assertEqual(audio.desired_levels(sources, config), {'app:Music': .4, 'app:Video': .1})
        config.update(mode='exclude', keys=['app:Video'])
        self.assertEqual(audio.desired_levels(sources, config), {'app:Music': .4, 'app:New': .25})
        config.update(master=0)
        self.assertEqual(audio.desired_levels(sources, config), {'app:Music': 0, 'app:New': 0})
        config.update(master=1)
        self.assertEqual(audio.desired_levels(sources, config), {'app:Music': .8, 'app:New': .5})
        self.assertEqual(gains, {'app:Music': .8, 'app:Video': .2})

    @patch.object(audio, 'Send')
    def test_independent_captures_and_cleanup(self, factory):
        sends = {}
        apps = audio.streams(self.calls + [stream(3, 'Music', 30), stream(4, 'Video', 40)])
        config = {self.first: dict(mode='add', keys=['app:Music'], levels={'app:Music': .4}, master=.5),
                  self.second: dict(mode='exclude', keys=['app:Video'], levels={'app:Music': .9})}
        factory.side_effect = [Mock(), Mock()]
        audio.sync_mixes([], self.destinations, apps, config, sends)
        first = sends[self.first, 'app:Music']
        second = sends[self.second, 'app:Music']
        first.sync.assert_called_once_with([], set(), [3], [1], .2)
        second.sync.assert_called_once_with([], set(), [3], [2], .9)
        del config[self.first]
        audio.sync_mixes([], self.destinations, apps, config, sends)
        first.close.assert_called_once()
        second.close.assert_not_called()
        config[self.second]['keys'].append('app:Music')
        audio.sync_mixes([], self.destinations, apps, config, sends)
        second.close.assert_called_once()
        self.assertFalse(sends)


@unittest.skipUnless(os.getenv('QI_PRIVATE_SOUND') == '1' and os.getenv('XDG_RUNTIME_DIR', '').startswith('/tmp/'),
                     'private PipeWire required')
class Audio(unittest.TestCase):
    def test_forced_router_exit_stops_all_sends(self):
        with subprocess.Popen([sys.executable, os.environ['QI_SEND_SCRIPT']],
                              text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
            try:
                destinations = json.loads(proc.stdout.readline())['destinations']
                config = {app['key']: dict(mode='exclude', keys=[]) for app in destinations}
                proc.stdin.write(json.dumps(config) + '\n')
                proc.stdin.flush()
                for _ in range(8):
                    mixes = json.loads(proc.stdout.readline())['mixes']
                    if len(mixes) == 2 and all(len(m['active']) == 2 for m in mixes.values()):
                        break
                else:
                    self.fail('Expected two sends for each capture')
                self.assertIn('qi-send-', subprocess.check_output(['pw-link', '-l'], text=True))
            finally:
                proc.kill()
                proc.wait(timeout=5)
            for _ in range(30):
                if 'qi-send-' not in subprocess.check_output(['pw-link', '-io'], text=True):
                    return
                time.sleep(.05)
            self.fail('A loopback survived the router')

    def test_selective_links(self):
        with subprocess.Popen([sys.executable, os.environ['QI_SEND_SCRIPT']],
                              text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
            def read():
                return json.loads(proc.stdout.readline())

            def configure(config, counts):
                proc.stdin.write(json.dumps(config) + '\n')
                proc.stdin.flush()
                for _ in range(8):
                    mixes = read()['mixes']
                    if {k: len(v['active']) for k, v in mixes.items()} == counts:
                        return mixes
                self.fail(f'Missing active routes: {mixes}')

            def check_inputs(call, private):
                links = subprocess.check_output(['pw-link', '-l'], text=True).splitlines()
                for name, expected in [('Call', call), ('Private', private)]:
                    inputs = links[links.index(name + ':input_FL') + 1:]
                    peers = []
                    for line in inputs:
                        if not line.startswith(' '):
                            break
                        peers.append(line)
                    self.assertTrue(any('qa:monitor' in p or 'qa-source:capture' in p for p in peers), peers)
                    self.assertEqual(sum('qi-send-' in p for p in peers), expected, peers)

            try:
                targets = {x['name']: x['key'] for x in read()['destinations']}
                call, private = targets['Call'], targets['Private']
                config = {call: dict(mode='add', keys=[])}
                state = configure(config, {call: 0})
                apps = {x['name']: x['key'] for x in state[call]['sources']}
                music, video = apps['Music'], apps['Video']
                config[call].update(keys=[music, video], levels={music: .4, video: .3})
                configure(config, {call: 2})
                config[call]['levels'][music] = .1
                configure(config, {call: 2})
                check_inputs(2, 0)
                config[private] = dict(mode='exclude', keys=[music])
                state = configure(config, {call: 2, private: 1})
                self.assertEqual(state[private]['active'], [video])
                check_inputs(2, 1)
                del config[call]
                configure(config, {private: 1})
                check_inputs(0, 1)
                # A slider update and deselection can arrive in a single read.
                proc.stdin.write(json.dumps(config) + '\n')
                configure({}, {})
                check_inputs(0, 0)
                self.assertNotIn('qi-send-', subprocess.check_output(['pw-link', '-l'], text=True))
                configure(config, {private: 1})
            finally:
                proc.stdin.close()
                proc.wait(timeout=5)
            self.assertNotIn('qi-send-', subprocess.check_output(['pw-link', '-l'], text=True))


if __name__ == '__main__':
    unittest.main()
