#include "MarkdownEditor.h"
#include <QGuiApplication>
#include <QCoreApplication>
#include <QTextList>
#include <QQmlEngine>
#include <QQmlComponent>
#include <QQuickWindow>
#include <memory>
#include <cstdio>

static void require(bool condition, const char* message) {
    if (!condition) {
        std::fprintf(stderr, "%s\n", message);
        qFatal("%s", message);
    }
}

int main(int argc, char** argv) {
    QGuiApplication app(argc, argv);
    QQuickWindow window;
    window.resize(400, 200);
    QQmlEngine engine;
    QQmlComponent component(&engine);
    component.setData("import QtQuick\nTextEdit { textFormat: TextEdit.MarkdownText; font.pixelSize: 14 }", QUrl());
    if (!component.isReady()) qFatal("%s", qPrintable(component.errorString()));
    std::unique_ptr<QObject> owner(component.create());
    auto* editor = qobject_cast<QQuickItem*>(owner.get());
    require(editor, "Could not create real text editor");
    editor->setParentItem(window.contentItem());
    window.show();
    editor->forceActiveFocus();
    app.processEvents();
    auto document = [&]() { return editor->property("textDocument").value<QQuickTextDocument*>()->textDocument(); };
    auto select = [&](int first, int last) {
        require(QMetaObject::invokeMethod(editor, "select", Q_ARG(int, first), Q_ARG(int, last)), "Could not select editor text");
    };
    MarkdownEditor formatting;
    formatting.setEditor(editor);
    formatting.resetDocument();
    document()->setPlainText("Body");
    select(0, 4);
    formatting.format("bold");
    require(document()->toMarkdown().contains("**Body**"), "Bold was not serialized");
    require(editor->property("selectionStart").toInt() == 0 && editor->property("selectionEnd").toInt() == 4,
            "Formatting unexpectedly collapsed the selection");
    formatting.format("italic");
    QTextCursor cursor(document());
    cursor.setPosition(1);
    require(cursor.charFormat().fontItalic(), "Italic was not applied");
    formatting.format("heading2");
    require(document()->begin().blockFormat().headingLevel() == 2, "Missing heading level");

    auto previous = QPointer<QTextDocument>(document());
    formatting.resetDocument();
    QCoreApplication::sendPostedEvents(nullptr, QEvent::DeferredDelete);
    require(previous.isNull(), "Old owned document was not released");
    require(document()->isEmpty(), "New note retained old content");
    require(document()->defaultFont().pixelSize() == 14, "New note lost editor font");
    QTextCursor fresh(document());
    require(!fresh.charFormat().fontItalic() && fresh.charFormat().fontWeight() < QFont::DemiBold,
            "New note inherited prior formatting");

    select(0, 0);
    formatting.format("bold");
    formatting.format("italic");
    QKeyEvent typing(QEvent::KeyPress, Qt::Key_T, Qt::NoModifier, "Typing");
    QCoreApplication::sendEvent(&window, &typing);
    auto markdown = document()->toMarkdown();
    require(markdown.contains("Typing"), "Typing event did not reach the editor");
    require(markdown.contains("***Typing***"), "Formatting before typing did not affect inserted text");
    document()->undo();
    require(document()->isEmpty(), "Formatting required an extra undo before removing typed text");
    formatting.resetDocument();
    select(0, 0);
    formatting.format("bold");
    QInputMethodEvent input;
    input.setCommitString(QString::fromUtf8("é漢"));
    QCoreApplication::sendEvent(&window, &input);
    require(document()->toMarkdown().contains(QString::fromUtf8("**é漢**")), "IME commit lost the chosen typing style");
    formatting.resetDocument();

    document()->setPlainText("[ ]");
    select(0, 0);
    formatting.format("bullet");
    select(3, 3);
    QKeyEvent space(QEvent::KeyPress, Qt::Key_Space, Qt::NoModifier, " ");
    QCoreApplication::sendEvent(editor, &space);
    require(document()->begin().blockFormat().marker() == QTextBlockFormat::MarkerType::Unchecked,
            "Typed checklist did not become a task marker");
    require(document()->toPlainText().isEmpty(), "Checklist prefix was left in the note");

    formatting.resetDocument();
    select(0, 0);
    formatting.format("table");
    QTextCursor tableCursor(document());
    tableCursor.setPosition(editor->property("cursorPosition").toInt());
    auto* table = tableCursor.currentTable();
    require(table && table->rows() == 2 && table->columns() == 2, "Missing editable table");
    qInfo("PASS formatting, fresh document ownership/style, typed checklist and table");
}
