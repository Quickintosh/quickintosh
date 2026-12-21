"""Capture policy tests. No display or personal audio devices are opened."""
import base64
import os
import shutil
import subprocess
from pathlib import Path
import sys
import tempfile
from unittest import TestCase, skipUnless
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"modules/quickintosh/gaming/library"))
import game_capture as capture
import video_store as store


class Clips(TestCase):
    def setUp(self):
        context = tempfile.TemporaryDirectory(dir='/dev/shm' if Path('/dev/shm').exists() else None)
        self.addCleanup(context.cleanup)
        self.home = Path(context.name)
        self.events = []
        self.worker = capture.Recorder(self.home, self.home/"Videos", "HEADLESS-1",
                                       "a/b../Example", lambda **event: self.events.append(event))

        self.addCleanup(self.worker.release)

    def part(self, index):
        path = self.home/f"run1-{index:07d}.ts"
        path.write_bytes(b"example")
        return path

    def test_custom_directory_is_verified_at_save_time(self):
        target = self.home / "Escolhido 01"
        target.mkdir()
        key = store.folder_id(target)
        with patch.dict(os.environ, QUICKINTOSH_CLIP_DIRECTORY=str(target), QUICKINTOSH_CLIP_FOLDER_ID=key):
            self.assertEqual(store.folder(), target)
            target.rename(self.home / "Unmounted")
            with self.assertRaisesRegex(store.CaptureError, "destination"):
                store.export([(self.part(1), 1)], target, "Game")
            self.assertFalse(target.exists())
            target.mkdir()
            with self.assertRaisesRegex(store.CaptureError, "destination"):
                store.folder()
        for folder in ("relative", str(self.home/"missing"), str(self.home/"sub"/"..")):
            with patch.dict(os.environ, QUICKINTOSH_CLIP_DIRECTORY=folder):
                with self.assertRaisesRegex(store.CaptureError, "destination"):
                    store.folder()
        alias = self.home / "alias"
        alias.symlink_to(target, target_is_directory=True)
        with patch.dict(os.environ, QUICKINTOSH_CLIP_DIRECTORY=str(alias)):
            with self.assertRaisesRegex(store.CaptureError, "destination"):
                store.folder()

    def test_off_and_no_monitor_fallback(self):
        with patch.object(capture.subprocess, "Popen") as child:
            self.worker.start()
            child.assert_not_called()
        for name in ("", "-a", "DP-1\n", "DP-1,DP-2", "x" * 160):
            with self.assertRaises(capture.CaptureError):
                capture.Recorder(self.home, self.home, name, "Example")
        for setting in ({"fps":120}, {"height":480}, {"seconds":1}, {"seconds":9000}, {"audio":1}):
            with self.assertRaises(capture.CaptureError):
                self.worker.configure(setting)

    def test_replay_precision_and_limits(self):
        for seconds in (0, 5, 6, 59, 60, 135, 899, 900):
            self.worker.configure({"seconds":seconds})
            self.assertEqual(self.worker.limit, seconds)
        for invalid in (-1, 4, 901, True, 45.0, "5"):
            with self.assertRaisesRegex(store.CaptureError, "config"):
                self.worker.configure({"seconds":invalid})
            self.assertEqual(self.worker.limit, 900)

    def test_two_readers_and_clock(self):
        timeline = self.worker.frames
        timeline.append(self.part(0), 2, 5, True)
        timeline.append(self.part(1), 1.5, 5, True)
        for i in range(2, 7):
            timeline.append(self.part(i), 2, 5, False)
        self.assertEqual(6, timeline.buffered)
        self.assertEqual(3.5, timeline.recorded)
        self.assertEqual([4, 5, 6], [int(p.stem.split("-")[1]) for p, _ in timeline.replay])
        self.assertEqual(5, len(list(self.home.glob("*.ts"))))
        timeline.trim(0)
        self.assertEqual(2, len(list(self.home.glob("*.ts"))))
        timeline.clear_record()
        self.assertFalse(list(self.home.glob("*.ts")))

    def test_explicit_discard_keeps_replay(self):
        self.worker.command({"op":"setup", "seconds":10})
        self.worker.command({"op":"start"})
        self.worker.frames.append(self.part(1), 2, 10, True)
        self.worker.command({"op":"pause"})
        with self.assertRaises(capture.CaptureError):
            self.worker.command({"op":"setup", "seconds":30, "audio":True})
        self.worker.command({"op":"resume"})
        self.worker.command({"op":"discard"})
        self.assertEqual(0, self.worker.frames.recorded)
        self.assertEqual(2, self.worker.frames.buffered)
        self.assertTrue(self.worker.frames.replay[0][0].exists())

    def test_sound_is_never_microphone(self):
        with patch.object(capture.subprocess, "check_output", side_effect=["speakers", "1 mic\n"]):
            with self.assertRaisesRegex(capture.CaptureError, "audio"):
                capture.audio_source()
        with patch.object(capture.subprocess, "check_output", side_effect=["out", "1 mic\n2 out.monitor\n"]):
            self.assertEqual("out.monitor", capture.audio_source())

    def test_no_success_or_data_loss_on_error(self):
        self.worker.command({"op":"start"})
        self.worker.frames.append(self.part(0), 1, 0, True)
        with patch.object(store, "require_space", side_effect=store.CaptureError("space")):
            with self.assertRaisesRegex(capture.CaptureError, "space"):
                self.worker.command({"op":"stop"})
        self.assertFalse(any("saved" in event for event in self.events))
        self.assertEqual(1, self.worker.frames.recorded)
        self.assertTrue(self.worker.frames.record[0][0].exists())
        self.assertFalse(list(self.home.rglob("*.mp4")))

    def test_failed_exit_keeps_only_manually_recorded_parts(self):
        self.worker.command({"op":"setup","seconds":10})
        self.worker.command({"op":"start"})
        self.worker.prefix="run1-"
        self.part(0)
        self.part(1)
        self.worker.harvest()
        self.worker.command({"op":"pause"})
        self.part(2)
        self.worker.harvest()
        self.assertFalse(store.drafts(self.home))
        with patch.object(capture, "export", side_effect=capture.CaptureError("space")):
            with self.assertRaisesRegex(capture.CaptureError, "space"):
                self.worker.command({"op":"quit"})
        self.assertTrue(self.worker.done)
        self.assertFalse(self.events[-1].get("saved"))
        self.worker.release()
        row,=store.drafts(self.home)
        self.assertEqual(len(b"example"),row["bytes"])
        draft=self.home/row["draft"]
        self.assertEqual(1,len(list(draft.glob("*.ts"))))
        with patch.object(store, "require_space", side_effect=capture.CaptureError("space")):
            with self.assertRaisesRegex(capture.CaptureError, "space"):
                store.complete_draft(self.home,self.worker.target,row["draft"])
        self.assertTrue(draft.is_dir())
        store.complete_draft(self.home,self.worker.target,row["draft"],discard=True)
        self.assertFalse(draft.exists())

    def test_no_draft_for_replay_empty_or_discard(self):
        self.worker.prefix="run1-"
        self.worker.command({"op":"setup","seconds":15})
        self.part(0)
        self.part(1)
        self.worker.harvest()
        self.assertFalse(store.drafts(self.home))
        self.worker.command({"op":"start"})
        self.worker.release()
        self.assertFalse(list(self.home.glob("record-*")))
        self.worker.command({"op":"discard"})
        self.worker.command({"op":"start"})
        self.part(2)
        self.worker.harvest()
        self.worker.command({"op":"discard"})
        self.assertFalse(list(self.home.glob("record-*")))
        self.assertEqual(2,len(self.worker.frames.replay))

    def test_active_recording_and_unrelated_files_are_off_limits(self):
        draft=store.Draft.create(self.home,"Demo")
        draft.append(self.part(0),2)
        for key in ("../"+draft.directory.name,".",draft.directory.name):
            with self.assertRaises((OSError,store.CaptureError)):
                store.complete_draft(self.home,self.worker.target,key,discard=True)
        self.assertTrue(self.part(0).exists())
        draft.close()
        link=self.home/("record-"+"f"*32)
        link.symlink_to(draft.directory)
        with self.assertRaises(store.CaptureError):store.complete_draft(self.home,self.worker.target,link.name,True)
        self.assertTrue(draft.directory.is_dir())

    @skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"needs local FFmpeg")
    def test_draft_exports_decodable_file_after_process_restart(self):
        source=self.part(0)
        subprocess.run(["ffmpeg","-v","error","-nostdin","-y","-f","lavfi","-i","color=c=red:s=160x90:d=1",
                        "-c:v","libx264","-threads","1","-f","mpegts",str(source)],check=True)
        draft=store.Draft.create(self.home,"Game")
        draft.append(source,store.probe(source))
        draft.close()
        source.unlink()
        row=store.complete_draft(self.home,self.worker.target,draft.directory.name)
        self.assertAlmostEqual(1,row["seconds"],delta=.15)
        self.assertFalse(store.drafts(self.home))
        clip,=store.gallery(self.worker.target)
        self.assertEqual(row["uri"],clip["uri"])
        subprocess.run(["ffmpeg","-v","error","-nostdin","-threads","1","-i",clip["uri"],"-f","null","-"],check=True)

    def test_gallery_only_own_videos(self):
        self.assertEqual("a b Example", store.name(self.worker.title))
        (self.home/"other.mp4").write_bytes(b"test")
        (self.home/"QG-20260101-000000-dababababe-x.mp4").symlink_to(self.home/"other.mp4")
        (self.home/"QG-20260101-000000-dababababe-y.mp4").write_bytes(b"x")
        self.assertEqual(["y"], [p["title"] for p in store.gallery(self.home)])
        with self.assertRaisesRegex(capture.CaptureError, "video"):
            store.export([(self.home/"other.mp4", 10)], self.home, "Game")

    def saved_clip(self):
        path = self.home / "QG-20260701-123456-abcdef0123-Game.mp4"
        path.write_bytes(b"my local game")
        return path, store.clip_info(path)

    def test_clip_edit_metadata_and_export_are_non_destructive(self):
        path, initial = self.saved_clip()
        store.edit_clip(self.home, dict(initial, action="rename", label="Turn  2"))
        store.edit_clip(self.home, dict(initial, action="favorite", favorite=True))
        row, = store.gallery(self.home)
        self.assertEqual(("Game", "Turn 2", True), (row["game"], row["title"], row["favorite"]))
        output = self.home / "export"
        output.mkdir()
        command = dict(row, action="copy", directory=str(output))
        result = store.edit_clip(self.home, command)
        self.assertEqual((output / path.name).read_bytes(), path.read_bytes())
        self.assertEqual(result["exported"], str(output / path.name))
        (output / path.name).write_bytes(b"already here")
        with self.assertRaisesRegex(store.CaptureError, "exists"):
            store.edit_clip(self.home, command)
        self.assertEqual((output / path.name).read_bytes(), b"already here")
        self.assertEqual(path.read_bytes(), b"my local game")

    def test_gallery_rejects_aliases_stale_and_unknown_operations(self):
        path, row = self.saved_clip()
        for key in ("../"+path.name, str(path), "other-file.mp4", "QG-20260701-123456-abcdef0123-../Game.mp4"):
            with self.assertRaises(store.CaptureError):
                store.edit_clip(self.home, dict(row, key=key, action="rename", label="oops"))
        for change in (dict(action="trash", confirmed=1), dict(action="delete"),
                       dict(action="favorite", favorite="false"), dict(action="rename", label="  ")):
            with self.assertRaises(store.CaptureError):
                store.edit_clip(self.home, dict(row, **change))
        other = self.home / "other"
        other.write_bytes(b"file")
        store.annotation(path).symlink_to(other)
        with self.assertRaises(store.CaptureError):
            store.edit_clip(self.home, dict(row, action="rename", label="new"))
        self.assertEqual(other.read_bytes(), b"file")
        path.write_bytes(b"new version")
        with self.assertRaisesRegex(store.CaptureError, "stale"):
            store.edit_clip(self.home, dict(row, action="trash", confirmed=True))
        path.unlink()
        path.symlink_to(other)
        with self.assertRaises(store.CaptureError):
            store.edit_clip(self.home, dict(row, action="trash", confirmed=True))
        self.assertEqual(other.read_bytes(), b"file")

    def test_trash_moves_only_registered_metadata_and_preview(self):
        path, row = self.saved_clip()
        thumb = path.with_suffix(".jpg")
        thumb.write_bytes(b"generated")
        store.annotate(path, {"previewRevision":store.revision(thumb.lstat())})
        store.edit_clip(self.home, dict(row, action="favorite", favorite=True))
        with patch.object(store.subprocess, "run") as trash:
            store.edit_clip(self.home, dict(row, action="trash", confirmed=True))
            self.assertEqual(trash.call_args_list[0].args[0][1:], ["trash", str(path)])
            self.assertEqual(trash.call_args_list[1].args[0][1:], ["trash", str(thumb), str(store.annotation(path))])
        thumb.write_bytes(b"unrelated photo")
        with patch.object(store.subprocess, "run") as trash:
            store.edit_clip(self.home, dict(row, action="trash", confirmed=True))
            self.assertEqual(trash.call_args_list[1].args[0][1:], ["trash", str(store.annotation(path))])
        store.annotation(path).write_bytes(b"unrelated notes")
        with patch.object(store.subprocess, "run") as trash:
            store.edit_clip(self.home, dict(row, action="trash", confirmed=True))
            self.assertEqual(trash.call_count, 1)

    def test_no_fallback_delete_when_trash_is_unavailable(self):
        path, row = self.saved_clip()
        with patch.object(store.subprocess, "run", side_effect=OSError()) as trash:
            with self.assertRaisesRegex(store.CaptureError, "trash"):
                store.edit_clip(self.home, dict(row, action="trash", confirmed=True))
        self.assertEqual(trash.call_args.args[0][1:], ["trash", str(path)])
        self.assertEqual(path.read_bytes(), b"my local game")

    @skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs local FFmpeg")
    def test_trim_preserves_source_and_decodes(self):
        path, _ = self.saved_clip()
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i",
                        "testsrc2=size=160x90:rate=24:d=2", "-f", "lavfi", "-i",
                        "sine=frequency=440:duration=2", "-threads", "1", "-c:v", "libx264",
                        "-c:a", "aac", str(path)], check=True)
        original = path.read_bytes()
        row = store.clip_info(path)
        store.edit_clip(self.home, dict(row, action="inspect"))
        row, = store.gallery(self.home)
        self.assertEqual((160,90), (row["width"], row["height"]))
        strip = store.timeline_image(self.home, row)
        self.assertEqual(strip["key"], path.name)
        self.assertTrue(strip["preview"].startswith("data:image/jpeg;base64,"))
        self.assertTrue(base64.b64decode(strip["preview"].split(",")[1], validate=True).startswith(b"\xff\xd8"))
        self.assertFalse(list(self.home.glob("timeline-*.jpg")))
        for start, end in ((0, 350), (-1, 1700), (800, 400), (500, 2050), (0.5, 1500)):
            with self.assertRaisesRegex(store.CaptureError, "range"):
                store.edit_clip(self.home, dict(row, action="trim", start=start, end=end))
        saved = store.edit_clip(self.home, dict(row, action="trim", start=500, end=1500))["saved"]
        self.assertNotEqual(saved["uri"], row["uri"])
        self.assertEqual(original, path.read_bytes())
        self.assertEqual(len(store.gallery(self.home)), 2)
        self.assertAlmostEqual(saved["seconds"], 1, delta=.12)
        self.assertTrue(saved.get("preview"))
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-threads", "1", "-i",
                        saved["uri"], "-map", "0:v", "-map", "0:a", "-f", "null", "-"], check=True)

    def test_many_commands_one_read(self):
        read, write = os.pipe()
        self.addCleanup(os.close, read)
        os.write(write, b'{"op":"setup","seconds":5}\n{"op":"start"}\n{"op":"discard"}\n{"op":"quit"}\n')
        os.close(write)
        self.worker.serve(read)
        self.assertEqual(["setup", "start", "discard", "quit"], [event["op"] for event in self.events])
        self.assertFalse(self.worker.child)
