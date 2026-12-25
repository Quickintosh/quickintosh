#include "CodeColors.h"
#include <QElapsedTimer>
#include <QGuiApplication>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QTextBlock>
#include <QTextLayout>
#include <cstdio>
#include <memory>

static int failures = 0;
static QQuickItem* editor;
static QTextDocument* document() { return editor->property("textDocument").value<QQuickTextDocument*>()->textDocument(); }

static void require(bool condition, const QString& message) {
    if (condition) return;
    std::fprintf(stderr, "%s\n", qPrintable(message));
    ++failures;
}

// The colour of each character as a letter: c comment, s string, n number, k keyword, m name, . none.
static QString colours(int line) {
    const QTextBlock block = document()->findBlockByNumber(line);
    QString out(block.length() - 1, '.');
    const QHash<QRgb, QChar> kinds{{0xff5d6c79, 'c'}, {0xffc41a16, 's'}, {0xff1c00cf, 'n'}, {0xff9b2393, 'k'}, {0xff326d74, 'm'}};
    for (const auto& range : block.layout()->formats())
        for (int i = range.start; i < range.start + range.length && i < out.size(); ++i)
            out[i] = kinds.value(range.format.foreground().color().rgb(), '?');
    return out;
}

int main(int argc, char** argv) {
    QGuiApplication app(argc, argv);
    QQmlEngine engine;
    QQmlComponent component(&engine);
    component.setData("import QtQuick\nTextEdit { textFormat: TextEdit.PlainText; font.pixelSize: 13 }", QUrl());
    std::unique_ptr<QObject> owner(component.create());
    editor = qobject_cast<QQuickItem*>(owner.get());
    if (!editor) qFatal("Could not create the text editor");
    CodeColors colors;
    colors.setEditor(editor);
    const auto show = [&](const QString& name, const QString& text) {
        colors.setContent({{"name", name}, {"text", text}});
        app.processEvents();
    };
    const auto expect = [&](int line, const QString& wanted) {
        const QString got = colours(line);
        require(got == wanted, QString("%1 line %2\ntext   %3\nwanted %4\ngot    %5").arg(colors.content().value("name").toString()).arg(line)
            .arg(document()->findBlockByNumber(line).text(), wanted, got));
    };

    show("a.txt", "if 1 \"two\"");
    require(!colors.active(), "Plain text got a language");
    expect(0, "..........");

    show("a.cpp", "int a = 0x1F; // all\n/* one\ntwo */ return \"x\\\"y\";\nf('a', it's);");
    expect(0, "kkk.....nnnn..cccccc");
    expect(1, "cccccc");
    expect(2, "cccccc.kkkkkk.ssssss.");
    expect(3, "..sss........");

    show("a.py", "def f(x): # say\n  \"\"\"one\n  two\"\"\" + 'z'\n@cached");
    expect(0, "kkk.......ccccc");
    expect(1, "..ssssss");
    expect(2, "ssssssss...sss");
    expect(3, "mmmmmmm");

    show("a.sh", "echo a#b $HOME # end\nif true; then");
    expect(0, ".........mmmmm.ccccc");
    expect(1, "kk.......kkkk");

    show("a.yaml", "- name: don't  # why\n  url: http://a.b\n  on: true\n[x]");
    expect(0, "..mmmm.........ccccc");
    expect(1, "..mmm............");
    expect(2, "..mm..kkkk");

    show("a.html", "<a href=\"x\">if 1</a> <!-- no\n--> <br\n class='y'/>");
    expect(0, "kk.mmmm.sssk....kkkk.ccccccc");
    expect(1, "ccc.kkk");
    expect(2, ".mmmmm.ssskk");

    show("a.json", "{\"a\": [1.5, true, \"b\"]}");
    expect(0, ".sss...nnn..kkkk..sss..");

    // What arrives later is coloured with what is already open.
    show("a.js", "/* a\n");
    require(QMetaObject::invokeMethod(editor, "insert", Q_ARG(int, document()->characterCount() - 1), Q_ARG(QString, "b */ let c")), "insert");
    app.processEvents();
    expect(1, "cccc.kkk..");

    // A long line stays plain, and a large text costs little.
    show("a.js", QString("let a;").repeated(2000) + "\nlet b");
    require(!colours(0).contains('k'), "A line without end was coloured");
    expect(1, "kkk..");
    QString large;
    while (large.size() < 512 * 1024) large += "const value = compute(12, \"text\", other); // a comment\n";
    QElapsedTimer time;
    time.start();
    show("a.txt", large);
    const auto plain = time.restart();
    show("a.js", large);
    const auto coloured = time.elapsed();
    std::printf("512 KB: plain %lld ms, coloured %lld ms\n", plain, coloured);
    require(coloured < 1000 + plain * 8, "Colouring lays the text out for every line");
    require(colours(5).startsWith("kkkkk"), "The large text was not coloured");

    time.start();
    colors.setDark(true);
    app.processEvents();
    require(time.elapsed() < 1000 + plain * 8, "New colours lay the text out for every line");
    require(colours(5).startsWith("?????"), "The colours did not follow the appearance");
    editor = nullptr;
    owner.reset(); // The editor may go first.
    colors.setContent({{"name", "a.py"}});
    require(!colors.active(), "Colours without a text");
    return failures;
}
