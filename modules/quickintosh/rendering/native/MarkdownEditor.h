#pragma once
#include <QObject>
#include <QPointer>
#include <QQuickItem>
#include <QQuickTextDocument>
#include <QKeyEvent>
#include <QCoreApplication>
#include <QInputMethodEvent>
#include <QRegularExpression>
#include <QTextBlock>
#include <QTextCursor>
#include <QTextDocument>
#include <QTextList>
#include <QTextTable>
#include <QtQml/qqmlregistration.h>
#include <optional>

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
        clearTypingStyle();
        if (m_editor) m_editor->installEventFilter(this);
        emit editorChanged();
    }

    Q_INVOKABLE void resetDocument() {
        if (!m_editor) return;
        clearTypingStyle();
        auto* wrapper = m_editor->property("textDocument").value<QQuickTextDocument*>();
        if (!wrapper) return;
        auto* document = new QTextDocument(m_editor);
        document->setDefaultFont(m_editor->property("font").value<QFont>());
        auto previous = m_ownedDocument;
        wrapper->setTextDocument(document);
        m_ownedDocument = document;
        if (previous) previous->deleteLater();
    }

    Q_INVOKABLE void clearTypingStyle() {
        m_typingBold.reset();
        m_typingItalic.reset();
    }

    Q_INVOKABLE void format(const QString& action) {
        auto* document = textDocument();
        if (!document) return;
        QTextCursor cursor(document);
        const int start = m_editor->property("selectionStart").toInt();
        const int end = m_editor->property("selectionEnd").toInt();
        cursor.setPosition(start);
        cursor.setPosition(end, QTextCursor::KeepAnchor);
        if (!cursor.hasSelection() && (action == "bold" || action == "italic")) {
            // QTextCursor and TextSelection operate on copies of the insertion
            // cursor. Remember the chosen style until actual text is committed.
            if (action == "bold") m_typingBold = !m_typingBold.value_or(cursor.charFormat().fontWeight() >= QFont::DemiBold);
            else m_typingItalic = !m_typingItalic.value_or(cursor.charFormat().fontItalic());
            return;
        }
        clearTypingStyle();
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
        if (action != "bold" && action != "italic")
            m_editor->setProperty("cursorPosition", cursor.position());
        emit edited();
    }

signals:
    void editorChanged();
    void edited();

protected:
    bool eventFilter(QObject* object, QEvent* event) override {
        if (object != m_editor || m_forwarding) return false;
        if (event->type() == QEvent::MouseButtonPress) clearTypingStyle();
        if (event->type() == QEvent::InputMethod) {
            const auto* input = static_cast<QInputMethodEvent*>(event);
            if (!input->commitString().isEmpty()) return commitTyping(event);
        }
        if (event->type() != QEvent::KeyPress) return false;
        const auto* key = static_cast<QKeyEvent*>(event);
        if (key->matches(QKeySequence::Bold)) {
            format("bold");
            return true;
        }
        if (key->matches(QKeySequence::Italic)) {
            format("italic");
            return true;
        }
        if (key->matches(QKeySequence::Undo) || key->matches(QKeySequence::Redo)
            || (key->key() >= Qt::Key_Home && key->key() <= Qt::Key_PageDown)) clearTypingStyle();
        if (key->key() != Qt::Key_Space || key->modifiers() != Qt::NoModifier) {
            if (key->matches(QKeySequence::Paste)
                || (!key->text().isEmpty() && !(key->modifiers() & (Qt::ControlModifier | Qt::AltModifier))
                    && key->key() != Qt::Key_Backspace && key->key() != Qt::Key_Delete && key->key() != Qt::Key_Escape
                    && key->key() != Qt::Key_Tab && key->key() != Qt::Key_Backtab))
                return commitTyping(event);
            return false;
        }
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
        if (action.isEmpty()) return commitTyping(event);
        cursor.beginEditBlock();
        cursor.movePosition(QTextCursor::StartOfBlock, QTextCursor::KeepAnchor);
        cursor.removeSelectedText();
        m_editor->setProperty("cursorPosition", cursor.position());
        format(action);
        cursor.endEditBlock();
        return true;
    }

private:
    bool commitTyping(QEvent* event) {
        if (!m_typingBold.has_value() && !m_typingItalic.has_value()) return false;
        QPointer<QTextDocument> document = textDocument();
        const int start = m_editor->property("selectionStart").toInt();
        QTextCursor editBlock(document);
        editBlock.beginEditBlock();
        m_forwarding = true;
        QCoreApplication::sendEvent(m_editor, event);
        m_forwarding = false;
        const int end = m_editor->property("cursorPosition").toInt();
        if (document && document == textDocument() && end > start) {
            QTextCursor cursor(document);
            cursor.setPosition(start);
            cursor.setPosition(end, QTextCursor::KeepAnchor);
            QTextCharFormat style;
            if (m_typingBold.has_value()) style.setFontWeight(*m_typingBold ? QFont::Bold : QFont::Normal);
            if (m_typingItalic.has_value()) style.setFontItalic(*m_typingItalic);
            cursor.mergeCharFormat(style);
            emit edited();
        }
        // Group the native input and its style in the same undo operation.
        editBlock.endEditBlock();
        return true;
    }

    QTextDocument* textDocument() const {
        if (!m_editor) return nullptr;
        auto* wrapper = m_editor->property("textDocument").value<QQuickTextDocument*>();
        return wrapper ? wrapper->textDocument() : nullptr;
    }
    QPointer<QQuickItem> m_editor;
    QPointer<QTextDocument> m_ownedDocument;
    std::optional<bool> m_typingBold;
    std::optional<bool> m_typingItalic;
    bool m_forwarding = false;
};
