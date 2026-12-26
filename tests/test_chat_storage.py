"""Exercise the history singleton with local fixtures and no provider or keyring."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import test_qml_interface as qml

SOURCE = Path(os.getenv("QUICKINTOSH_TEST_SOURCE", Path(__file__).resolve().parents[1] / "shell/src"))
APP = '''import QtQuick
import Quickshell
import "store"
Scope {
    Timer {
        interval: 5
        running: true
        repeat: true
        onTriggered: {
            if (!AiChats.loaded) return
            stop()
            run()
        }
    }
    function run() {
        %s
    }
}
'''


@unittest.skipUnless(qml.QS, "requires Quickshell")
class History(unittest.TestCase):
    def test_queue_and_restart(self):
        with tempfile.TemporaryDirectory(prefix="chat ' revisão ") as folder:
            home = Path(folder)
            store = home / "store"
            store.mkdir()
            (store / "qmldir").write_text("singleton AiChats AiChats.qml\n")
            shutil.copyfile(SOURCE / "ui/topbar/statusarea/ai/AiChats.qml", store / "AiChats.qml")
            history = home / ".config/macos-shell/ai-chats"
            history.mkdir(parents=True)
            (history / "index.json").write_text('[{"id":"chat_123_4","title":"Old"}]')
            (history / "chat_123_4.json").write_text('{"messages":[{"role":"user","content":"Olá"}]}')

            def run(script):
                with patch.dict(os.environ, HOME=folder, XDG_CONFIG_HOME=str(home / ".config")):
                    log = qml.Interface.run_qml(self, folder, APP % script)
                self.assertIn("HISTORY_OK", log)
                self.assertNotIn("TypeError", log)

            run('''
        AiChats.loadChat("chat_123_4", old => {
            if (old.messages[0].content !== "Olá") { Qt.exit(1); return }
            const messages = [{role: "user", content: "Olá   mundo 😀"}]
            const id = AiChats.saveChat(messages, "local", "")
            for (let i = 0; i < 20; ++i) {
                messages.push({role: "assistant", content: "Resposta " + i})
                AiChats.saveChat(messages, "local", id)
            }
            AiChats.updateChatTitle(id, " “Revisão  final” ")
            AiChats.deleteChat("chat_123_4")
            AiChats.loadChat(id, result => {
                if (!result || result.messages.length !== 21) { Qt.exit(2); return }
                console.log("HISTORY_OK")
                Qt.quit()
            })
        })''')
            index = json.loads((history / "index.json").read_text())
            self.assertEqual(len(index), 1)
            self.assertEqual(index[0]["title"], "Revisão final")
            self.assertEqual(index[0]["messageCount"], 21)
            self.assertFalse((history / "chat_123_4.json").exists())
            body = json.loads((history / (index[0]["id"] + ".json")).read_text())
            self.assertEqual(body["messages"][0]["content"], "Olá   mundo 😀")
            self.assertEqual(body["messages"][-1]["content"], "Resposta 19")
            run('''
        const id = AiChats.chats[0].id
        AiChats.loadChat(id, result => {
            if (result.model !== "local") { Qt.exit(3); return }
            const text = "á".repeat(150000)
            const large = AiChats.saveChat([{role: "user", content: text}], "local", "")
            AiChats.loadChat(large, copy => {
                if (!copy || copy.messages[0].content !== text) { Qt.exit(4); return }
                AiChats.clearAllChats()
                AiChats.loadChat(id, missing => {
                    if (missing !== null) { Qt.exit(5); return }
                    console.log("HISTORY_OK")
                    Qt.quit()
                })
            })
        })''')
            self.assertEqual(list(history.iterdir()), [history / "index.json"])
            self.assertEqual(json.loads((history / "index.json").read_text()), [])
