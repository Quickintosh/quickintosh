#include "FolderWatch.h"
#include <QCoreApplication>
#include <QElapsedTimer>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QTemporaryDir>
#include <cstdio>
#include <memory>

static int failures = 0;
static void require(bool condition, const char *message) {
    if (condition) return;
    std::fprintf(stderr, "%s\n", message);
    ++failures;
}
template <typename F> static bool until(F done, int limit = 5000) {
    QElapsedTimer timer;
    timer.start();
    while (!done() && timer.elapsed() < limit) QCoreApplication::processEvents(QEventLoop::WaitForMoreEvents | QEventLoop::AllEvents, 20);
    return done();
}
static void settle() { until([] { return false; }, 60); }
static void write(const QString &path, const char *data = "x") {
    QFile file(path);
    if (!file.open(QIODevice::WriteOnly)) qFatal("Could not write %s", qPrintable(path));
    file.write(data);
}
static int descriptors() { return int(QDir("/proc/self/fd").entryList(QDir::NoDotAndDotDot | QDir::AllEntries | QDir::System).size()); }

int main(int argc, char **argv) {
    QCoreApplication app(argc, argv);
    QTemporaryDir home;
    const QString folder = home.path() + "/Pictures/Screenshots";
    QStringList seen;
    const int before = descriptors();
    {
        FolderWatch watch;
        QObject::connect(&watch, &FolderWatch::finished, [&](const QString &path) { seen << path; });

        // A folder that is not there yet, two levels deep, is watched as soon as it is made.
        watch.setFolder(folder + "/");
        require(watch.folder() == folder && !watch.watching(), "a missing folder counts as watched");
        QDir().mkpath(home.path() + "/Pictures");
        settle();
        require(!watch.watching(), "its parent was taken for the folder");
        QDir().mkpath(folder);
        require(until([&] { return watch.watching(); }), "the folder that appeared is not watched");

        // Announced when it is closed, not when it is made or while it is written.
        QFile slow(folder + "/slow é.png");
        require(slow.open(QIODevice::WriteOnly), "could not write");
        slow.write("part");
        slow.flush();
        settle();
        require(seen.isEmpty(), "an unfinished file was announced");
        slow.close();
        require(until([&] { return !seen.isEmpty(); }) && seen == QStringList{folder + "/slow é.png"}, "a finished file was not announced once");

        // Written under a hidden name and renamed, as grim and most browsers do.
        seen.clear();
        write(folder + "/.half.png");
        QFile::rename(folder + "/.half.png", folder + "/whole.png");
        QDir().mkdir(folder + "/folder");
        QDir().mkdir(home.path() + "/moved");
        QDir().rename(home.path() + "/moved", folder + "/moved");
        require(until([&] { return !seen.isEmpty(); }), "a renamed file was not announced");
        settle();
        require(seen == QStringList{folder + "/whole.png"}, "something else than the finished file was announced");

        // Removing the folder does not end the watch.
        seen.clear();
        QDir(folder).removeRecursively();
        require(until([&] { return !watch.watching(); }), "a removed folder counts as watched");
        QDir().mkpath(folder);
        require(until([&] { return watch.watching(); }), "the folder that came back is not watched");
        write(folder + "/again.png");
        require(until([&] { return seen.contains(folder + "/again.png"); }), "a file in the folder that came back was not announced");

        // A folder renamed away takes its files along: they are not in this one.
        seen.clear();
        QDir().rename(folder, home.path() + "/old");
        require(until([&] { return !watch.watching(); }), "a folder renamed away counts as watched");
        write(home.path() + "/old/elsewhere.png");
        settle();
        require(seen.isEmpty(), "a file was announced from a folder renamed away");

        // Off means that nothing is open.
        watch.setEnabled(false);
        settle();
        require(descriptors() == before, "a watch that is off keeps something open");
        QDir().mkpath(folder);
        write(folder + "/unseen.png");
        settle();
        require(seen.isEmpty(), "a watch that is off announced a file");
        watch.setEnabled(true);
        require(watch.watching(), "turned on again, it does not watch");

        // From the signal itself, as a page that closes does.
        QObject::connect(&watch, &FolderWatch::finished, [&] { watch.setEnabled(false); });
        write(folder + "/last.png");
        require(until([&] { return !watch.enabled(); }), "the last file was not announced");
    }
    settle();
    require(descriptors() == before, "a watch leaves something open behind");

    // In QML the properties arrive one by one: it starts when all are set.
    qmlRegisterType<FolderWatch>("Test", 1, 0, "FolderWatch");
    QQmlEngine engine;
    QQmlComponent component(&engine);
    component.setData(("import Test\nFolderWatch { folder: '" + home.path() + "/made/here'; create: true }").toUtf8(), QUrl());
    std::unique_ptr<QObject> made(component.create());
    require(made && made->property("watching").toBool() && QFileInfo(home.path() + "/made/here").isDir(), "the folder was not made");
    if (!made) std::fprintf(stderr, "%s\n", qPrintable(component.errorString()));

    // Without permission it says so and gives up, instead of looking again and again.
    if (geteuid() != 0) {
        QDir().mkpath(home.path() + "/closed/inside");
        QFile::setPermissions(home.path() + "/closed", {});
        FolderWatch closed;
        closed.setFolder(home.path() + "/closed/inside");
        require(!closed.watching(), "a folder without permission counts as watched");
        QFile::setPermissions(home.path() + "/closed", QFile::ReadOwner | QFile::WriteOwner | QFile::ExeOwner);
    }
    if (!failures) std::puts("folder watch: passed");
    return failures ? 1 : 0;
}
