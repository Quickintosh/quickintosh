package main

import (
	"os"
	"path/filepath"
	"testing"
)

func TestServiceCache(t *testing.T) {
	t.Setenv("HOME", "")
	t.Setenv("XDG_CACHE_HOME", "")
	t.Setenv("TMPDIR", t.TempDir())
	dir, closeCache, err := checkCache()
	if err != nil {
		t.Fatal(err)
	}
	st, err := os.Stat(dir)
	if err != nil || st.Mode().Perm() != 0700 {
		t.Fatal("not private", err)
	}
	closeCache()
	if _, err := os.Stat(dir); !os.IsNotExist(err) {
		t.Fatal("temporary cache left behind")
	}
	home := t.TempDir()
	t.Setenv("HOME", home)
	dir, closeCache, err = checkCache()
	if err != nil || dir != filepath.Join(home, ".cache", "quickintosh") {
		t.Fatal(dir, err)
	}
	closeCache()
	if _, err := os.Stat(dir); err != nil {
		t.Fatal(err)
	}
}

func TestArchMigrationPolicy(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "quickintosh-lock")
	include := filepath.Join(dir, "quickintosh-system-auth")
	must(t, os.WriteFile(path, []byte("# Quickintosh Arch host policy\nauth include quickintosh-system-auth\n"), 0644))
	if sharedArchPolicy("arch", path) {
		t.Fatal("missing include")
	}
	must(t, os.WriteFile(include, []byte("auth required pam_unix.so\n"), 0644))
	if !sharedArchPolicy("arch", path) || sharedArchPolicy("debian", path) {
		t.Fatal("wrong migration target")
	}
	must(t, os.Chmod(include, 0666))
	if sharedArchPolicy("arch", path) {
		t.Fatal("writable include")
	}
	must(t, os.Chmod(include, 0644))
	must(t, os.WriteFile(path, []byte("# modified locally\n"), 0644))
	if sharedArchPolicy("arch", path) {
		t.Fatal("unexpected policy")
	}
}
