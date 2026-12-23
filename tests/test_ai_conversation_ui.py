"""The assistant window against fake providers: the exact requests, and what replies, errors and cancelling leave behind.

Everything goes through the window's own field and buttons. tests/fixtures/ai-conversation.json holds what was
recorded; each run leaves its own copy in the output directory to compare with or, after a deliberate change, keep.
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import takewhile
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
import time

EXPECTED = Path(__file__).parent / "fixtures/ai-conversation.json"
AI = Path("ui/topbar/statusarea/ai")
HOSTS = ("api.anthropic.com", "api.openai.com", "generativelanguage.googleapis.com")
SHELL = """import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.ui.topbar.statusarea.ai
ShellRoot {
    AiWindow { id: ai; onClosing: opened = false }
    TestCase { id: pointer; when: false }
    function all(item, test) {
        const found = test(item) ? [item] : []
        for (const child of item.children) found.push(...all(child, test))
        return found
    }
    function input() { return all(ai.testWindow.contentItem, item => item.placeholderText !== undefined)[0] }
    function chat() { return all(ai.testWindow.contentItem, item => item.footerItem && item.positionViewAtEnd)[0] }
    function labels(item) {
        if (!item.visible || item.positionViewAtEnd || item.placeholderText !== undefined) return []
        const own = item.renderType !== undefined && item.lineCount !== undefined && item.text ? [item.text] : []
        return own.concat(...Array.from(item.children).map(labels))
    }
    IpcHandler {
        target: "assistant"
        function ready(): bool { return AiConfig.keysLoaded && AiChats.loaded && I18n.ready }
        function open(opened: bool): void { ai.opened = opened }
        function present(): bool { return !!ai.testWindow }
        function type(text: string): void { input().text = text; input().forceActiveFocus() }
        function typed(): string { return input().text }
        function click(label: string): void {
            const button = all(ai.testWindow.contentItem, item => item.text === label && item.visible)[0].parent
            pointer.mouseClick(button, button.width / 2, button.height / 2)
        }
        function state(): string {
            const model = chat().model, shown = []
            for (let i = 0; i < model.count; i++) shown.push([model.get(i).role, model.get(i).content])
            return JSON.stringify({ shown, waiting: chat().footerItem.visible, enabled: input().enabled, placeholder: input().placeholderText, labels: labels(ai.testWindow.contentItem) })
        }
    }
}
"""


class Server(ThreadingHTTPServer):
    """Records every request and answers with the next scripted reply."""
    daemon_threads = True

    def __init__(self):
        self.requests, self.replies, self.done = [], [], 0
        self.turn, self.go_on = threading.Lock(), threading.Event()
        super().__init__(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.serve_forever, daemon=True).start()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"])).decode()
        headers = {name: value for name, value in self.headers.items() if name.lower() not in ("host", "content-length")}
        self.server.requests.append({"request": f"{self.command} {self.path}", "headers": headers, "body": body})
        with self.server.turn:
            status, parts = self.server.replies.pop(0) if self.server.replies else (599, ["unexpected request"])
            try:
                self.send_response(status)
                if parts[-1] is CUT:
                    self.send_header("Content-Length", "100000")
                self.end_headers()
                for part in parts:
                    if part is HOLD:
                        self.server.go_on.wait(20)
                        self.server.go_on.clear()
                    elif part is PAUSE:
                        time.sleep(.5)
                    elif part is not CUT:
                        self.wfile.write(part if isinstance(part, bytes) else part.encode())
                        self.wfile.flush()
                        time.sleep(.03)
            except (BrokenPipeError, ConnectionResetError):
                pass
            self.server.done += 1


HOLD, PAUSE, CUT = object(), object(), object()


def events(*values, prefix="data: ", end="\n\n"):
    return "".join(prefix + (value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)) + end for value in values)


def anthropic(*texts, calls=(), stop="end_turn"):
    values = [{"type": "message_start", "message": {"id": "m"}}]
    values += [{"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}} for text in texts]
    for index, (name, args) in enumerate(calls, 1):
        text = json.dumps(args)
        values.append({"type": "content_block_start", "index": index, "content_block": {"type": "tool_use", "id": f"toolu_{index}", "name": name, "input": {}}})
        values += [{"type": "content_block_delta", "index": index, "delta": {"type": "input_json_delta", "partial_json": part}} for part in (text[:7], text[7:])]
    values += [{"type": "message_delta", "delta": {"stop_reason": "tool_use" if calls else stop}}, {"type": "message_stop"}]
    return "event: ping\n" + events(*values)


def openai(*texts, calls=()):
    values = [{"choices": [{"index": 0, "delta": {"content": text}}]} for text in texts]
    for index, (name, args) in enumerate(calls):
        text = json.dumps(args)
        values.append({"choices": [{"delta": {"tool_calls": [{"index": index, "id": f"call_{index}", "type": "function", "function": {"name": name, "arguments": ""}}]}}]})
        values += [{"choices": [{"delta": {"tool_calls": [{"index": index, "function": {"arguments": part}}]}}]} for part in (text[:7], text[7:])]
    values += [{"choices": [{"delta": {}, "finish_reason": "tool_calls" if calls else "stop"}]}, "[DONE]"]
    return events(*values)


def gemini(*texts, calls=()):
    values = [{"candidates": [{"content": {"role": "model", "parts": [{"text": text}]}}]} for text in texts]
    values += [{"candidates": [{"content": {"parts": [{"functionCall": {"name": name, "args": args}}]}}]} for name, args in calls]
    return events(*values, {"usageMetadata": {}})


def ollama(*texts, calls=()):
    return events(*({"message": {"role": "assistant", "content": text}, "done": False} for text in texts), {"done": True}, prefix="", end="\n")


STREAM = {"anthropic": anthropic, "openai": openai, "google": gemini, "ollama": ollama,
          "relay": openai, "claudish": anthropic, "geminish": gemini}
CUSTOM = {"relay": "openai-compat", "claudish": "anthropic", "geminish": "gemini"}


def title(provider, text):
    """Not at once: the list of chats is still being written and would drop the change."""
    kind = STREAM[provider]
    return (200, [PAUSE, json.dumps({anthropic: {"content": [{"type": "text", "text": text}]},
                              openai: {"choices": [{"message": {"content": text}}]},
                              gemini: {"candidates": [{"content": {"parts": [{"text": text}]}}]},
                              ollama: {"message": {"content": text}}}[kind])])


def torn(text):
    """A reply cut in the middle of a line and, further on, of a character."""
    data = text.encode()
    accent = next((i for i, byte in enumerate(data) if byte > 0x7f), len(data) // 2)
    return (200, [data[:9], data[9:accent + 1], data[accent + 1:]])


class Desktop:
    """One start of the shell with a profile of its own."""

    def __init__(self, options, environment, name, **config):
        self.server, self.name, self.steps = Server(), name, []
        self.address = f"http://127.0.0.1:{self.server.server_port}"
        self.temporary = tempfile.TemporaryDirectory(prefix="qi-ai-")
        self.root = root = Path(self.temporary.name)
        shell, self.home = root / "shell", root / "home"
        shell.mkdir()
        source, target = options.source, shell
        for part in (*AI.parts, None):  # Only the assistant's own folder is a copy.
            for item in source.iterdir():
                if item.name not in (part, "shell.qml"):
                    if part is None:
                        text = item.read_text()
                        for host in HOSTS:
                            text = text.replace("https://" + host, f"{self.address}/{host}")
                        if item.name == "AiWindow.qml":
                            text = text.replace("id: root", "id: root; property var testWindow: null", 1)
                            text = text.replace("id: win", "id: win; Item { Component.onCompleted: root.testWindow = win }", 1)
                        (target / item.name).write_text(text)
                    else:
                        (target / item.name).symlink_to(item)
            if part:
                source, target = source / part, target / part
                target.mkdir()
        (shell / "shell.qml").write_text(SHELL)
        self.config = self.home / ".config/macos-shell"
        self.config.mkdir(parents=True)
        custom = [{"id": id, "endpoint": f"{self.address}/{id}", "format": form, "model": id + "-1"} for id, form in CUSTOM.items()]
        (self.config / "ai.json").write_text(json.dumps({"ollamaHost": self.address + "/ollama", "ollamaModel": "llama", "customProviders": custom, **config}))
        self.keyring = root / "keyring"
        self.keyring.mkdir()
        for provider in (*STREAM, "nowhere"):
            (self.keyring / provider).write_text(f"fake-{provider}-key")
        programs = root / "bin"
        programs.mkdir()
        for program, script in {
            "date": "echo 'Tuesday 23 December 2025, 12:00'",
            "hyprctl": f"""[ "$1" = activewindow ] || exec {shutil.which("hyprctl", path=environment["PATH"])} "$@"\nprintf '%s' '{{"class":"kitty","title":"x"}}'""",
            "ollama": "printf 'NAME ID\\nllama 1\\nmistral 2\\n'",
            "secret-tool": f"""cd {self.keyring}; case $1 in lookup) cat "$3";; store) cat > "$4";; clear) rm "$3";; esac""",
        }.items():
            (programs / program).write_text(f"#!/bin/sh\n{script}\n")
            (programs / program).chmod(0o755)
        self.environment = {**environment, "PATH": f"{programs}:{environment['PATH']}", "HOME": str(self.home),
                            "XDG_CONFIG_HOME": str(self.home / ".config"), "XDG_STATE_HOME": str(root / "state"),
                            "XDG_DATA_HOME": str(root / "data"), "XDG_CACHE_HOME": str(root / "cache"),
                            "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nonexistent"}
        self.environment.pop("DISPLAY", None)
        self.qs, self.shell, self.output = environment["QUICKINTOSH_TEST_QS"], shell, options.output

    def __enter__(self):
        with (self.output / f"{self.name}.log").open("w") as log:
            self.process = subprocess.Popen([self.qs, "--no-duplicate", "-p", str(self.shell)], env=self.environment, stdout=log, stderr=log)
        self.until(lambda: self.ipc("ready") == "true")
        self.open()
        return self

    def __exit__(self, *_):
        (self.output / f"{self.name}.json").write_text(json.dumps(self.steps, ensure_ascii=False, indent=1))
        self.process.terminate()
        self.process.wait(10)
        self.server.shutdown()
        self.temporary.cleanup()

    def ipc(self, *command):
        return subprocess.run([self.qs, "-p", str(self.shell), "ipc", "call", "assistant", *command], env=self.environment,
                              capture_output=True, text=True, timeout=20).stdout.rstrip("\n")

    def until(self, check):
        end = time.monotonic() + 20
        while not (value := check()):
            assert self.process.poll() is None and time.monotonic() < end, f"{self.name} stopped after step {len(self.steps)}"
            time.sleep(.05)
        return value

    def open(self):
        self.ipc("open", "true")
        self.until(lambda: self.ipc("present") == "true")
        time.sleep(.3)

    def close(self):
        self.ipc("open", "false")
        self.until(lambda: self.ipc("present") == "false")

    def settle(self, holding):
        """Wait until every reply was delivered and nothing changes any more."""
        previous, since = None, 0

        def quiet():
            nonlocal previous, since
            now = (self.ipc("state"), len(self.server.requests), self.server.done)
            if now != previous:
                previous, since = now, time.monotonic()
            return time.monotonic() - since > .3 and not self.server.replies and (holding or now[1] == now[2])

        self.until(quiet)
        return json.loads(previous[0])

    def record(self, step, holding=False):
        state = self.settle(holding)
        requests, self.server.requests, self.server.done = self.server.requests, [], self.server.done - len(self.server.requests)
        for request in requests:
            body = json.loads(request["body"])
            assert json.dumps(body, ensure_ascii=False, separators=(",", ":")) == request["body"]
            request["body"] = body
        self.steps.append({"step": step, "requests": requests, "state": state})
        return state

    def picture(self, name):
        subprocess.run(["grim", str(self.output / f"{self.name}-{name}.png")], env=self.environment, check=True, timeout=10)

    def reply(self, *replies):
        self.server.replies += [(200, [reply]) if isinstance(reply, str) else reply for reply in replies]

    def say(self, text, *replies, holding=False):
        self.reply(*replies)
        self.ipc("type", text)
        for _ in range(4):  # The menu of slash commands takes the first Return for itself.
            subprocess.run(["wtype", "-k", "Return"], env=self.environment, check=True, timeout=5)
            time.sleep(.15)
            if (left := self.ipc("typed")) == "" or not left.startswith("/"):
                break
        return self.record(text, holding)

    def click(self, label, *replies):
        self.reply(*replies)
        self.ipc("click", label)
        return self.record(f"[{label}]")

    def go_on(self, step):
        self.server.go_on.set()
        return self.record(step)

    def files(self):
        time.sleep(1.2)  # Preferences are written after a delay.
        return {str(path.relative_to(self.root)): (json.loads(path.read_text()) if path.suffix == ".json" else path.read_text())
                for directory in (self.home, self.keyring) for path in sorted(directory.rglob("*"))
                if path.is_file() and (path.is_relative_to(self.config) or path.is_relative_to(self.keyring) or path.suffix == ".txt")}


def conversation(desktop, provider):
    """Plain, several turns, tools approved, refused and blocked."""
    stream = STREAM[provider]
    desktop.say("Olá, \"quem\" é você?\\", torn(stream("Sou ", "o **João**", " 😀.")), title(provider, " \"Apresentação\nbreve\" "))
    desktop.say("Second message", stream("Second reply"))
    if provider in ("anthropic", "openai", "google"):
        desktop.say("Run it", stream("I will run it", calls=[("run", {"command": "printf 'a\\nb'"})]))
        desktop.picture("approve")
        desktop.click("Approve", stream("Done"))
        note = str(desktop.home / "note.txt")
        desktop.say("Several", stream(calls=[("write", {"path": note, "content": "é one\ntwo\n"}), ("edit", {"path": note, "old_text": "two", "new_text": "2"}), ("read", {"path": note})]))
        desktop.click("Approve")
        desktop.picture("edit")
        desktop.click("Approve")
        desktop.click("Decline", stream("Finished"))
        desktop.say("Danger", stream("Now", calls=[("run", {"command": "userdel nobody-here"})]), stream("Refused once"), (200, [PAUSE, stream("Refused twice")]))
        desktop.say("Danger and more", stream(calls=[("run", {"command": "userdel nobody-here"}), ("run", {"command": "echo fine"}), ("dance", {})]))
        desktop.say("What now?", stream("Nothing"))
    else:
        desktop.say("Run it", stream("Look:\n```run\necho hel", "lo\n```\n```read\n/nonexistent-file\n```\n"))
        desktop.click("Approve", stream("And"))
        desktop.click("Decline", stream("Done"))
        note = str(desktop.home / "note.txt")
        desktop.say("Files", stream(f"```write path={note}\none\ntwo\n```\n```edit path={note}\n<<<OLD\ntwo\n===\n2\n>>>\n```"))
        desktop.click("Approve", stream("Written"))
        desktop.click("Approve", stream("Edited"))
        desktop.say("Danger", stream("```run\nuserdel nobody-here\n```"))
    desktop.picture("end")
    desktop.close()
    desktop.open()
    desktop.picture("reopened")
    desktop.say("After reopening", stream("Still here"))


def introduction(desktop, provider):
    """Providers added by the user speak one of the formats above, at their own address and with their own key."""
    stream = STREAM[provider]
    desktop.say("Hello", stream("Hi"), title(provider, "Greeting"))
    desktop.say("Run it", stream("Running", calls=[("run", {"command": "echo hello"})]))
    desktop.click("Approve", stream("Done"))


def failures(desktop, provider):
    stream = STREAM[provider]
    detail = json.dumps({"error": {"message": "The detail"}})
    answers = [(401, detail), (400, detail), (404, json.dumps({"error": "short"})), (418, "<html>"), (429, json.dumps({"message": "slow down"})), (503, "")]
    for status, body in answers if provider == "anthropic" else answers[:1]:
        desktop.say(f"Fail {status}", (status, [body]))
    desktop.say("Cut", (200, [stream("Half an ans"), PAUSE, CUT]))
    desktop.say("Garbage", (200, ["data: {broken\n\ndata: null\n\n{also broken\n"]), title(provider, ""))
    desktop.say("Again", stream("Works"))


def broken_stream(desktop, provider):
    """Anthropic reports errors inside a stream that stays open; the window is usable again at once."""
    broken = events({"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Part"}},
                    {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}, {"type": "error", "error": {}})
    desktop.say("One", (200, [broken, HOLD, anthropic(" rest")]), holding=True)
    desktop.reply(title(provider, "Late"))
    desktop.go_on("the stream ends")
    desktop.say("Two", (200, [broken, HOLD, anthropic(" never shown")]), holding=True)
    desktop.say("/clear", holding=True)
    desktop.go_on("the abandoned stream ends")
    desktop.say("Three", anthropic("Fresh"), title(provider, "Fresh title"))


def cancelling(desktop, provider):
    """Closing the window in the middle of a reply drops it; the message stays."""
    stream = STREAM[provider]
    desktop.say("Slow", (200, [stream("Partial"), HOLD, stream(" more")]), holding=True)
    desktop.picture("streaming")
    desktop.close()
    desktop.server.go_on.set()
    time.sleep(.5)
    desktop.open()
    desktop.record("reopened")
    desktop.say("Still there?", stream("Yes"))
    desktop.say("Tool", stream("Asking", calls=[("run", {"command": "echo never"})]))
    desktop.close()
    desktop.open()
    desktop.record("reopened")
    desktop.say("Skip it", stream("Skipped"))


def commands(desktop, provider):
    desktop.say("/help")
    desktop.say("/nonsense")
    desktop.say("/clear")
    desktop.say("/key remove anthropic")
    desktop.say("No key")
    desktop.say("/model set claude-test")
    desktop.ipc("type", "")
    desktop.say("/key set anthropic fake-new-key")
    desktop.say("First", anthropic("One"), title("anthropic", "The first"))
    desktop.say("/chat new")
    desktop.say("/provider set openai")
    desktop.say("/provider set openai key fake-typed-key")
    desktop.say("/model set gpt-test")
    desktop.say("Second", openai("Two", calls=[("run", {"command": "echo tool"})]))
    desktop.click("Approve", openai("Three"), title("openai", "The second"))
    desktop.say("/chat list")
    second, first = (chat["id"] for chat in json.loads((desktop.config / "ai-chats/index.json").read_text()))
    desktop.say(f"/chat load {first}")
    desktop.say("Continued", openai("Four"))
    desktop.say(f"/chat load {second}")
    desktop.say("Continued too", openai("Five"))
    desktop.say(f"/chat delete {second}")
    desktop.say(f"/add local {desktop.address}/local openai-compat local-1")
    desktop.say("/provider set local key fake-local-key")
    desktop.say("Hello", openai("Six"), title("relay", "The third"))
    desktop.say("/chat list")
    desktop.say("/chat clear")
    desktop.say("/provider set ollama")
    desktop.close()


def unreachable(desktop, provider):
    desktop.say("Anyone?")
    desktop.say("/provider set nowhere")
    desktop.say("Anyone there?")


def normalized(transcript, desktop):
    """Names for what differs between runs, and one copy of the prompt and tools that every request repeats."""
    text = json.dumps(transcript, ensure_ascii=False)
    for value, name in ((desktop.address, "http://fake"), (str(desktop.root), "/tmp/test")):
        text = text.replace(value, name)
    for index, chat in enumerate(dict.fromkeys(re.findall(r"chat_\d+_\d+", text)), 1):
        text = text.replace(chat, f"chat-{index}")
    text = re.sub(r'"(updatedAt|savedAt)": \d+', r'"\1": "time"', text)
    return json.loads(text)


def shortened(transcripts):
    """Name every system prompt and tool list, and leave out the messages and bubbles that were already there."""
    known = {}

    def name(value, kind):
        text = json.dumps(value, ensure_ascii=False)
        return known.setdefault(text, f"<{kind} {sum(other.startswith('<' + kind) for other in known.values()) + 1}>")

    def news(values, earlier):
        lines = [json.dumps(value) for value in values]
        kept = max((sum(1 for _ in takewhile(lambda pair: pair[0] == pair[1], zip(lines, before))) for before in earlier), default=0)
        earlier.append(lines)
        return [f"<the same {kept}>", *values[kept:]] if kept else values

    for transcript in transcripts.values():
        sent, shown = [], []
        for step in transcript["steps"]:
            step["state"]["shown"] = news(step["state"]["shown"], shown)
            for request in step["requests"]:
                body = request["body"]
                if "system" in body:
                    body["system"] = name(body["system"], "system")
                if "systemInstruction" in body:
                    part = body["systemInstruction"]["parts"][0]
                    part["text"] = name(part["text"], "system")
                if body.get("messages", [{}])[0].get("role") == "system":
                    body["messages"][0]["content"] = name(body["messages"][0]["content"], "system")
                if "tools" in body:
                    body["tools"] = name(body["tools"], "tools")
                messages = "messages" if "messages" in body else "contents"
                body[messages] = news(body[messages], sent)

    def block(items):
        return ",\n".join("  " + item for item in items)

    def dump(value):
        return json.dumps(value, ensure_ascii=False)

    sections = [("shared", [f"{dump(key)}: {value}" for value, key in known.items()])]
    sections += [(name, [dump(step) for step in (*transcript["steps"], transcript["files"])]) for name, transcript in transcripts.items()]
    return "{\n" + ",\n".join(f" {dump(name)}: {'{['[bool(index)]}\n{block(items)}\n {'}]'[bool(index)]}" for index, (name, items) in enumerate(sections)) + "\n}\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("environment", "source", "output"):
        parser.add_argument("--" + option, type=Path, required=True)
    options = parser.parse_args()
    options.output.mkdir(parents=True, exist_ok=True)
    environment = {**os.environ, **json.loads(options.environment.read_text())}
    assert Path(environment["XDG_RUNTIME_DIR"]).resolve().is_relative_to("/tmp")

    scenarios = [(conversation, provider) for provider in ("anthropic", "openai", "google", "ollama", "relay")]
    scenarios += [(introduction, provider) for provider in ("claudish", "geminish")]
    scenarios += [(failures, provider) for provider in ("anthropic", "openai", "google", "ollama")]
    scenarios += [(cancelling, provider) for provider in ("anthropic", "openai", "google", "ollama")]
    scenarios += [(broken_stream, "anthropic"), (commands, "anthropic"), (unreachable, "ollama")]
    transcripts, errors = {}, []
    for scenario, provider in scenarios:
        name = f"{scenario.__name__}-{provider}"
        config = {"provider": provider, "cloudModel": provider + "-model", "systemPrompt": " Answer in rhyme.\n" if provider == "google" else ""}
        if scenario is unreachable:
            config |= {"ollamaHost": "http://127.0.0.1:9", "customProviders": [{"id": "nowhere", "endpoint": "http://127.0.0.1:9/v1", "format": "openai-compat", "model": "none"}]}
        with Desktop(options, environment, name, **config) as desktop:
            scenario(desktop, provider)
            transcripts[name] = normalized({"steps": desktop.steps, "files": desktop.files()}, desktop)
        if scenario is not cancelling:  # What still arrives for a closed window finds nobody and says so.
            errors += re.findall(r".*(?:ReferenceError|TypeError|Binding loop|Unable to assign).*", (options.output / f"{name}.log").read_text())

    actual = shortened(transcripts)
    (options.output / EXPECTED.name).write_text(actual)
    assert not errors, errors
    assert actual == EXPECTED.read_text(), f"Compare {EXPECTED.name} in the output directory with tests/fixtures"
    print(f"PASS {len(transcripts)} conversations")


if __name__ == "__main__":
    main()
