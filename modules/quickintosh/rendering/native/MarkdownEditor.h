#pragma once
#include <QObject>
#include <QPointer>
#include <QQuickItem>
#include <QQuickTextDocument>
#include <QKeyEvent>
#include <QRegularExpression>
#include <QTextBlock>
#include <QTextCursor>
#include <QTextDocument>
#include <QTextList>
#include <QTextTable>
#include <QtQml/qqmlregistration.h>

class MarkdownEditor : public QObject {
    Q_OBJECT
    QML_ELEMENT
    Q_PROPERTY(QQuickItem* editor READ editor WRITE setEditor NOTIFY editorChanged)
public:
    using QObject::QObject;
    QQuickItem* editor() const { return m_editor; }
    void setEditor(QQuickItem* item) {
        if (m_editor == item) return;
        if (m_editor) m_editor->removeEventFilter(this);
        m_editor = item;
        if (m_editor) m_editor->installEventFilter(this);
        emit editorChanged();
    }

    Q_INVOKABLE void resetDocument() {
        if (!m_editor) return;
        auto* wrapper = m_editor->property("textDocument").value<QQuickTextDocument*>();
        if (!wrapper) return;
        auto* document = new QTextDocument(m_editor);
        document->setDefaultFont(m_editor->property("font").value<QFont>());
        auto previous = m_ownedDocument;
        wrapper->setTextDocument(document);
        m_ownedDocument = document;
        if (previous) previous->deleteLater();
    }

    Q_INVOKABLE void format(const QString& action) {
        auto* document = textDocument();
        if (!document) return;
        QTextCursor cursor(document);
        const int start = m_editor->property("selectionStart").toInt();
        const int end = m_editor->property("selectionEnd").toInt();
        cursor.setPosition(start);
        cursor.setPosition(end, QTextCursor::KeepAnchor);
        cursor.beginEditBlock();
        if (action.startsWith("heading")) {
            QTextBlockFormat block = cursor.blockFormat();
            const int level = action.mid(7).toInt();
            block.setHeadingLevel(level);
            cursor.mergeBlockFormat(block);
            QTextCharFormat style;
            style.setFontWeight(level ? QFont::Bold : QFont::Normal);
            style.setFontPointSize(level ? 24 - level * 2 : 11);
            cursor.mergeBlockCharFormat(style);
        } else if (action == "bullet" || action == "number" || action == "check") {
            QTextListFormat list;
            list.setStyle(action == "number" ? QTextListFormat::ListDecimal : QTextListFormat::ListDisc);
            list.setIndent(1);
            cursor.createList(list);
            if (action == "check") {
                auto block = cursor.blockFormat();
                block.setMarker(QTextBlockFormat::MarkerType::Unchecked);
                cursor.mergeBlockFormat(block);
            }
        } else if (action == "table") {
            QTextTableFormat table;
            table.setBorder(1);
            table.setCellPadding(6);
            table.setCellSpacing(0);
            cursor.insertTable(2, 2, table);
        } else {
            if (!cursor.hasSelection()) cursor.select(QTextCursor::WordUnderCursor);
            QTextCharFormat style;
            if (action == "bold")
                style.setFontWeight(cursor.charFormat().fontWeight() >= QFont::DemiBold ? QFont::Normal : QFont::Bold);
            else if (action == "italic")
                style.setFontItalic(!cursor.charFormat().fontItalic());
            else {
                cursor.endEditBlock();
                return;
            }
            cursor.mergeCharFormat(style);
        }
        cursor.endEditBlock();
        m_editor->setProperty("cursorPosition", cursor.position());
        emit edited();
    }

signals:
    void editorChanged();
    void edited();

protected:
    bool eventFilter(QObject* object, QEvent* event) override {
        if (object != m_editor || event->type() != QEvent::KeyPress) return false;
        const auto* key = static_cast<QKeyEvent*>(event);
        if (key->matches(QKeySequence::Bold)) {
            format("bold");
            return true;
        }
        if (key->matches(QKeySequence::Italic)) {
            format("italic");
            return true;
        }
        if (key->key() != Qt::Key_Space || key->modifiers() != Qt::NoModifier) return false;
        auto* document = textDocument();
        if (!document) return false;
        QTextCursor cursor(document);
        cursor.setPosition(m_editor->property("cursorPosition").toInt());
        const QString prefix = cursor.block().text().left(cursor.positionInBlock());
        const auto heading = QRegularExpression("^(#{1,6})$").match(prefix);
        QString action;
        if (heading.hasMatch()) action = "heading" + QString::number(heading.captured(1).size());
        else if (prefix == "-" || prefix == "*") action = "bullet";
        else if (prefix == "1.") action = "number";
        else if (prefix == "- [ ]" || (prefix == "[ ]" && cursor.currentList())) action = "check";
        if (action.isEmpty()) return false;
        cursor.beginEditBlock();
        cursor.movePosition(QTextCursor::StartOfBlock, QTextCursor::KeepAnchor);
        cursor.removeSelectedText();
        m_editor->setProperty("cursorPosition", cursor.position());
        format(action);
        cursor.endEditBlock();
        return true;
    }

private:
    QTextDocument* textDocument() const {
        if (!m_editor) return nullptr;
        auto* wrapper = m_editor->property("textDocument").value<QQuickTextDocument*>();
        return wrapper ? wrapper->textDocument() : nullptr;
    }
    QPointer<QQuickItem> m_editor;
    QPointer<QTextDocument> m_ownedDocument;
};
