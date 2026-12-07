#include "MarkdownEditor.h"
#include <QGuiApplication>
#include <QCoreApplication>
#include <QTextList>
#include <QQmlEngine>
#include <QQmlComponent>
#include <memory>

static void require(bool condition, const char* message) {
    if (!condition) qFatal("%s", message);
}

int main(int argc, char** argv) {
    QGuiApplication app(argc, argv);
    QQmlEngine engine;
    QQmlComponent component(&engine);
    component.setData("import QtQuick\nTextEdit { textFormat: TextEdit.MarkdownText; font.pixelSize: 14 }", QUrl());
    if (!component.isReady()) qFatal("%s", qPrintable(component.errorString()));
    std::unique_ptr<QObject> owner(component.create());
    auto* editor = qobject_cast<QQuickItem*>(owner.get());
    require(editor, "Could not create real text editor");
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
