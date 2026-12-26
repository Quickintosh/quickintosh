#pragma once
#include <QColor>
#include <QHash>
#include <QPointer>
#include <QQuickItem>
#include <QQuickTextDocument>
#include <QSet>
#include <QSyntaxHighlighter>
#include <QTextCursor>
#include <QTextDocument>
#include <QVariantMap>
#include <QtQml/qqmlregistration.h>

// How the lines of a family of languages are read. Only what colours need: comments, strings, numbers and words.
struct CodeGrammar {
    QList<QString> line;              // begins a comment that ends with the line
    QString open, close;              // around a comment of several lines
    QString quotes = "\"'";
    QList<QString> longQuotes;        // around a string of several lines
    QString marks;                    // a word that begins with one of these is a name, such as $path or @Override
    QSet<QString> words;
    bool caseless = false;
    bool tags = false;                // <name attribute="…">
    bool keys = false;                // name: value and [section], as configuration files are written
    bool wordComment = false;         // a line comment begins only where a word could, as in a#b of a shell
};

class CodeHighlighter : public QSyntaxHighlighter {
public:
    enum Kind { Comment, String, Number, Keyword, Name, Kinds };
    // Colouring a line takes time that grows with it, and a file made by a program has them without end.
    static constexpr int longestLine = 4096;

    // The document has to be empty. Colouring a text that is already there lays it out again for every line.
    CodeHighlighter(QTextDocument* document, const CodeGrammar& grammar, bool dark)
        : QSyntaxHighlighter(document), m_grammar(grammar) { paint(dark); }

    // rehighlight() would lay out the text again for every line of it. A change of the whole text, here of a
    // property that nothing reads, does so once.
    void setDark(bool dark) {
        paint(dark);
        QTextCursor all(document());
        all.select(QTextCursor::Document);
        QTextCharFormat changed;
        changed.setProperty(QTextFormat::UserProperty, dark);
        all.mergeCharFormat(changed);
    }

    static const CodeGrammar* grammarFor(const QString& fileName);

protected:
    // The state of a line is what still is open at its end: 0 nothing, 1 the comment, 2 and more a long quote,
    // -2 the inside of a tag.
    void highlightBlock(const QString& text) override {
        int state = previousBlockState() == -1 ? 0 : previousBlockState();
        setCurrentBlockState(state);
        if (text.size() > longestLine) return;
        const auto& g = m_grammar;
        const int size = text.size();
        int i = 0;
        if (state == 1) i = until(text, 0, g.close, Comment);
        else if (state >= 2) i = until(text, 0, g.longQuotes.value(state - 2), String, true);
        if (i < 0) return;
        bool inTag = state == -2;
        setCurrentBlockState(0);
        if (g.keys && !inTag) i = std::max(i, key(text, i));
        while (i < size) {
            const QChar c = text[i];
            if (c.isSpace()) { ++i; continue; }
            if (!g.open.isEmpty() && at(text, i, g.open)) {
                const int end = text.indexOf(g.close, i + g.open.size());
                if (end < 0) { setFormat(i, size - i, m_formats[Comment]); setCurrentBlockState(1); return; }
                setFormat(i, end + g.close.size() - i, m_formats[Comment]);
                i = end + g.close.size();
                continue;
            }
            if (comments(text, i)) { setFormat(i, size - i, m_formats[Comment]); return; }
            if (g.tags && !inTag) { // Everything between tags is the text of the document.
                if (c != '<') { ++i; continue; }
                int end = i + 1;
                while (end < size && (text[end] == '/' || text[end] == '!' || text[end] == '?')) ++end;
                while (end < size && (letter(text[end]) || text[end] == '-' || text[end] == ':')) ++end;
                setFormat(i, end - i, m_formats[Keyword]);
                inTag = end > i + 1;
                i = end;
                continue;
            }
            if (g.tags && (c == '>' || ((c == '/' || c == '?') && i + 1 < size && text[i + 1] == '>'))) {
                const int length = c == '>' ? 1 : 2;
                setFormat(i, length, m_formats[Keyword]);
                inTag = false;
                i += length;
                continue;
            }
            bool taken = false;
            for (int n = 0; n < g.longQuotes.size() && !taken; ++n) {
                if (!at(text, i, g.longQuotes[n])) continue;
                const int from = i;
                i = closing(text, i + g.longQuotes[n].size(), g.longQuotes[n]);
                setFormat(from, (i < 0 ? size : i) - from, m_formats[String]);
                if (i < 0) { setCurrentBlockState(2 + n); return; }
                taken = true;
            }
            if (taken) continue;
            if (g.quotes.contains(c)) {
                const int end = closing(text, i + 1, QString(c));
                // An apostrophe that nothing closes is one: a lifetime in Rust, a transposed matrix, a word in a value.
                if (end < 0 && c == '\'') { ++i; continue; }
                setFormat(i, (end < 0 ? size : end) - i, m_formats[String]);
                i = end < 0 ? size : end;
                continue;
            }
            if (digit(c)) {
                int end = i + 1;
                while (end < size && (letter(text[end]) || digit(text[end]) || text[end] == '.')) ++end;
                setFormat(i, end - i, m_formats[Number]);
                i = end;
                continue;
            }
            const bool mark = g.marks.contains(c);
            if (mark || letter(c)) {
                int end = i + 1;
                while (end < size && (letter(text[end]) || digit(text[end]) || (g.tags && text[end] == '-'))) ++end;
                const QString word = text.mid(i, end - i);
                if (g.words.contains(g.caseless ? word.toLower() : word)) setFormat(i, end - i, m_formats[Keyword]);
                else if ((mark && end > i + 1) || g.tags) setFormat(i, end - i, m_formats[Name]);
                i = end;
                continue;
            }
            ++i;
        }
        if (inTag) setCurrentBlockState(-2);
    }

private:
    static bool letter(QChar c) { return c.isLetter() || c == '_'; }
    static bool digit(QChar c) { return c >= '0' && c <= '9'; }
    static bool at(const QString& text, int i, const QString& what) {
        return QStringView(text).mid(i).startsWith(what);
    }
    bool comments(const QString& text, int i) const {
        if (m_grammar.wordComment && i > 0 && !text[i - 1].isSpace() && text[i - 1] != ';') return false;
        for (const auto& mark : m_grammar.line)
            if (at(text, i, mark)) return true;
        return false;
    }
    // The place behind the end of a string, or -1 if this line has none.
    static int closing(const QString& text, int from, const QString& mark) {
        for (int i = from; i < text.size(); ++i) {
            if (text[i] == '\\') { ++i; continue; }
            if (at(text, i, mark)) return i + mark.size();
        }
        return -1;
    }
    // What a line above left open. Returns where it ends, or -1 if it goes on below.
    int until(const QString& text, int from, const QString& mark, Kind kind, bool escapes = false) {
        int end = escapes ? closing(text, from, mark) : text.indexOf(mark, from);
        if (!escapes && end >= 0) end += mark.size();
        setFormat(from, (end < 0 ? text.size() : end) - from, m_formats[kind]);
        return end;
    }
    int key(const QString& text, int from) {
        int i = from;
        while (i < text.size() && (text[i].isSpace() || text[i] == '-')) ++i;
        if (i < text.size() && text[i] == '[') {
            const int end = text.indexOf(']', i);
            const auto rest = QStringView(text).mid(end + 1).trimmed();
            if (end >= 0 && (rest.isEmpty() || rest == u"]")) { setFormat(i, text.size() - i, m_formats[Keyword]); return text.size(); }
            return from;
        }
        int end = i;
        while (end < text.size() && !QStringView(u":=#\"'{[(<,").contains(text[end])) ++end;
        if (end == i || end >= text.size() || (text[end] != ':' && text[end] != '=')) return from;
        if (text[end] == ':' && end + 1 < text.size() && !text[end + 1].isSpace()) return from;
        setFormat(i, end - i, m_formats[Name]);
        return end;
    }
    void paint(bool dark) {
        const QColor light[Kinds] = {QColor(0x5d6c79), QColor(0xc41a16), QColor(0x1c00cf), QColor(0x9b2393), QColor(0x326d74)};
        const QColor night[Kinds] = {QColor(0x7f8c98), QColor(0xfc6a5d), QColor(0xd0bf69), QColor(0xfc5fa3), QColor(0x9ef1dd)};
        for (int i = 0; i < Kinds; ++i) m_formats[i].setForeground(dark ? night[i] : light[i]);
    }
    CodeGrammar m_grammar;
    QTextCharFormat m_formats[Kinds];
};

inline const CodeGrammar* CodeHighlighter::grammarFor(const QString& fileName) {
    static const auto words = [](const char* list) {
        const auto parts = QString::fromLatin1(list).split(' ');
        return QSet<QString>(parts.begin(), parts.end());
    };
    static const QHash<QString, CodeGrammar> grammars = [] {
        QHash<QString, CodeGrammar> all;
        CodeGrammar c{.line = {"//"}, .open = "/*", .close = "*/", .marks = "#@",
            .words = words("#define #elif #else #endif #error #if #ifdef #ifndef #include #pragma #undef abstract alignas alignof as async auto await base bool boolean break "
                "byte case catch chan char class concept const const_cast constexpr continue data decltype def default defer delete do double dynamic dynamic_cast else enum explicit "
                "export extends extern false final finally float fn for foreach friend from func fun function go goto guard if impl implements import in init inline instanceof int "
                "interface internal is let lock long loop map match mod move mut mutable namespace native new nil noexcept null nullptr object operator out override package private "
                "protected protocol pub public range readonly ref register reinterpret_cast require return sealed select self Self short signed sizeof static static_assert static_cast "
                "struct super switch synchronized template this throw throws trait transient true try type typealias typedef typeid typename typeof uint undefined union unsafe unsigned use "
                "using val var virtual void volatile when where while yield")};
        all["c"] = c;
        CodeGrammar script = c;
        script.quotes = "\"'";
        script.longQuotes = {"`"};
        script.marks = "@$";
        script.words += words("property signal required alias pragma of with enum debugger readonly component");
        all["script"] = script;
        all["python"] = {.line = {"#"}, .longQuotes = {"\"\"\"", "'''"}, .marks = "@",
            .words = words("and as assert async await break case class continue def del elif else except False finally for from global if import in is lambda match None nonlocal not or "
                "pass raise return self True try while with yield")};
        all["shell"] = {.line = {"#"}, .marks = "$",
            .words = words("begin break case continue do done elif else end esac eval exec exit export fi for function if in local readonly return select set shift source switch test then "
                "trap unset until while"), .wordComment = true};
        all["config"] = {.line = {"#", ";"}, .quotes = "\"", .words = words("true false yes no on off null none True False"), .keys = true, .wordComment = true};
        all["json"] = {.line = {"//"}, .open = "/*", .close = "*/", .quotes = "\"", .words = words("true false null")};
        all["markup"] = {.open = "<!--", .close = "-->", .tags = true};
        all["css"] = {.line = {"//"}, .open = "/*", .close = "*/", .marks = "@$#.",
            .words = words("@media @import @keyframes @font-face @supports @use @include @mixin @if @else @return important")};
        all["sql"] = {.line = {"--"}, .open = "/*", .close = "*/",
            .words = words("add all alter and as asc begin between by case check commit constraint create cross default delete desc distinct drop else end exists foreign from full group "
                "having if in index inner insert integer into is join key left like limit not null offset on or order outer primary references right rollback select set table text then "
                "transaction trigger union unique update using values varchar view when where with"), .caseless = true};
        all["lua"] = {.line = {"--"}, .open = "--[[", .close = "]]",
            .words = words("and break do else elseif end false for function goto if in local nil not or repeat return then true until while")};
        all["nix"] = {.line = {"#"}, .open = "/*", .close = "*/", .quotes = "\"", .longQuotes = {"''"},
            .words = words("assert builtins else false if import in inherit let null or rec then true with")};
        all["ruby"] = {.line = {"#"}, .marks = "@$:",
            .words = words("alias and begin break case class def do else elsif end ensure false for if in module next nil not or redo require rescue retry return self super then true "
                "undef unless until when while yield")};
        return all;
    }();
    static const QHash<QString, QString> families = [] {
        QHash<QString, QString> all;
        const auto put = [&](const char* family, const char* suffixes) {
            for (const auto& suffix : QString::fromLatin1(suffixes).split(' ')) all[suffix] = family;
        };
        put("c", "c h cc cpp cxx hh hpp hxx m mm java kt kts swift go rs cs scala dart glsl frag vert comp hlsl wgsl zig proto php groovy gradle v sv");
        put("script", "js mjs cjs jsx ts tsx qml vue");
        put("python", "py pyw pyi");
        put("shell", "sh bash zsh fish ksh bashrc zshrc profile bash_profile makefile gnumakefile mk dockerfile pkgbuild");
        put("config", "ini conf cfg toml yaml yml desktop service timer socket mount target properties env editorconfig gitconfig gitignore rules theme network");
        put("json", "json jsonc json5 webmanifest ipynb geojson");
        put("markup", "xml html htm xhtml svg xsl xslt plist ui qrc rss atom kml gpx");
        put("css", "css scss less sass");
        put("sql", "sql");
        put("lua", "lua");
        put("nix", "nix");
        put("ruby", "rb rake gemspec gemfile rakefile podfile");
        return all;
    }();
    const QString name = fileName.section('/', -1).toLower();
    const QString suffix = name.section('.', -1);
    const auto family = families.constFind(suffix);
    if (family == families.cend()) return nullptr;
    const auto grammar = grammars.constFind(*family);
    return grammar == grammars.cend() ? nullptr : &*grammar;
}

// Shows a text in an editor, and colours it if its name says that it is code. What is added to the editor
// later is coloured as well.
class CodeColors : public QObject {
    Q_OBJECT
    QML_ELEMENT
    Q_PROPERTY(QQuickItem* editor READ editor WRITE setEditor NOTIFY changed)
    // The name and the text of a file. Together, so that a new file is laid out once.
    Q_PROPERTY(QVariantMap content READ content WRITE setContent NOTIFY changed)
    Q_PROPERTY(bool dark READ dark WRITE setDark NOTIFY changed)
    Q_PROPERTY(bool active READ active NOTIFY changed)
public:
    using QObject::QObject;
    ~CodeColors() override { delete m_highlighter; }
    QQuickItem* editor() const { return m_editor; }
    QVariantMap content() const { return m_content; }
    bool dark() const { return m_dark; }
    bool active() const { return m_highlighter; }
    void setEditor(QQuickItem* editor) { if (editor != m_editor) { m_editor = editor; show(); } }
    void setContent(const QVariantMap& content) { if (content != m_content) { m_content = content; show(); } }
    void setDark(bool dark) {
        if (dark == m_dark) return;
        m_dark = dark;
        if (m_highlighter) m_highlighter->setDark(dark);
        emit changed();
    }
signals:
    void changed();
private:
    void show() {
        delete m_highlighter;
        if (m_editor) {
            m_editor->setProperty("text", QString());
            auto* wrapper = m_editor->property("textDocument").value<QQuickTextDocument*>();
            const auto* grammar = CodeHighlighter::grammarFor(m_content.value("name").toString());
            if (wrapper && wrapper->textDocument() && grammar)
                m_highlighter = new CodeHighlighter(wrapper->textDocument(), *grammar, m_dark);
            m_editor->setProperty("text", m_content.value("text").toString());
        }
        emit changed();
    }
    QPointer<QQuickItem> m_editor;
    QPointer<CodeHighlighter> m_highlighter;
    QVariantMap m_content;
    bool m_dark = false;
};
