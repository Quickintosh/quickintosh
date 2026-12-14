package main

import (
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"encoding/base64"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"strings"
	"testing"
	"time"
)

func must(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}
func ignore(string, int64) {}
func TestResume(t *testing.T) {
	path := t.TempDir() + "/file"
	must(t, os.WriteFile(path+".part", []byte("abc"), 0600))
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Range") == "" {
			w.Write([]byte("abcdef"))
			return
		}
		if r.Header.Get("Range") != "bytes=3-" {
			t.Error("resume missing")
		}
		w.Header().Set("Content-Range", "bytes 3-5/6")
		w.WriteHeader(206)
		w.Write([]byte("def"))
	}))
	defer server.Close()
	c := component{Size: 6, SHA256: "bef57ec7f53a6d40beb640a780a639c83bc29ac8a9816f1fc6c5c6dcd93c4721"}
	must(t, download(context.Background(), server.URL, path, c, ignore))
	must(t, os.Rename(path, path+".part"))
	c.SHA256 = strings.Repeat("a", 64)
	if err := download(context.Background(), server.URL, path, c, ignore); err == nil {
		t.Fatal("accepted corrupt download")
	}
}
func TestLifecycle(t *testing.T) {
	dir := t.TempDir()
	s := store{dir + "/opt", dir + "/state"}
	lock, err := s.lock()
	must(t, err)
	defer lock.Close()
	if _, err = s.lock(); err == nil {
		t.Fatal("second lock acquired")
	}
	pub, priv, err := ed25519.GenerateKey(rand.Reader)
	must(t, err)
	publicKey = base64.StdEncoding.EncodeToString(pub)
	defer func() { publicKey = "" }()
	makeRelease := func(i int64, version string) []byte {
		name := strings.Repeat("a", 32) + "-" + version
		p := dir + "/" + name
		must(t, os.Mkdir(p, 0755))
		must(t, os.WriteFile(p+"/hello", []byte(version), 0755))
		must(t, os.Symlink("hello", p+"/link"))
		out, err := exec.Command("python3", "-B", "-c", "from portable import *;import sys; print(json.dumps(archive(*map(Path,sys.argv[1:]))))", p, s.state+"/downloads").CombinedOutput()
		if err != nil {
			t.Fatalf("%v %s", err, out)
		}
		var c component
		must(t, json.Unmarshal(out, &c))
		payload, err := json.Marshal(manifest{Bundle: name, Sequence: i, Version: version, Components: []component{c}})
		must(t, err)
		data, err := json.Marshal(envelope{payload, ed25519.Sign(priv, payload)})
		must(t, err)
		return data
	}
	a := makeRelease(1, "2026.12.12.1")
	b := makeRelease(2, "2026.12.12.2")
	apply := func(d []byte) error { return s.install(context.Background(), d, ignore) }
	var expanded, installed int64
	must(t, s.install(context.Background(), a, func(name string, n int64) {
		switch {
		case name == "@extract-total":
			expanded = n
		case strings.HasPrefix(name, "@unpacked:"):
			if expanded == 0 {
				t.Fatal("missing extraction total")
			}
			if _, err := os.Stat(s.base + "/runtime/" + strings.TrimPrefix(name, "@unpacked:") + "/hello"); err != nil {
				t.Fatal(err)
			}
			installed += n
		}
	}))
	if expanded != int64(len("2026.12.12.1")) || installed != expanded {
		t.Fatalf("extraction report %d/%d", installed, expanded)
	}
	reject := func(ctx context.Context, version string) error {
		current, e := s.read("current")
		must(t, e)
		if current.Sequence != 1 || version != "2026.12.12.2" {
			t.Fatal("candidate exposed too early")
		}
		ctx, cancel, confirm := liveControl(ctx, strings.NewReader("failed\n"), &strings.Builder{})
		defer cancel()
		return confirm(ctx, version)
	}
	var total, checked int64
	scan := func(name string, n int64) {
		if name == "@verify-total" {
			total = n
		}
		if name == "@verified" {
			checked = n
		}
	}
	if s.installChecked(context.Background(), b, scan, reject) == nil {
		t.Fatal("accepted failed shell")
	}
	if total != 1 || checked != total {
		t.Fatal("missing live verification counters")
	}
	prior, e := s.read("current")
	must(t, e)
	if prior.Sequence != 1 {
		t.Fatal("failed shell replaced current")
	}
	must(t, s.installChecked(context.Background(), b, ignore, func(ctx context.Context, v string) error {
		ctx, cancel, confirm := liveControl(ctx, strings.NewReader("ready\n"), &strings.Builder{})
		defer cancel()
		return confirm(ctx, v)
	}))
	if apply(a) == nil {
		t.Fatal("accepted stale release")
	}
	current, err := s.read("current")
	must(t, err)
	must(t, os.WriteFile(s.base+"/current/manifest.json", []byte("broken"), 0644))
	backup := s.state + "/manifests/" + current.Version + ".json"
	must(t, os.WriteFile(backup, a, 0644))
	if _, err := s.repairIndex(); err == nil {
		t.Fatal("restored unrelated signed backup")
	}
	must(t, os.WriteFile(backup, b, 0644))
	restored, err := s.repairIndex()
	must(t, err)
	if string(restored) != string(b) {
		t.Fatal("incorrect recovery")
	}
	must(t, os.WriteFile(s.base+"/current/desktop/hello", []byte("bad"), 0755))
	if s.check(current) == nil {
		t.Fatal("damage missed")
	}
	must(t, apply(b))
	must(t, s.check(current))
	before, err := os.Readlink(s.base + "/previous")
	must(t, err)
	must(t, atomic(s.state+"/transactions/previous", []byte(before), 0600))
	must(t, link("releases/"+current.Version, s.base+"/previous"))
	must(t, s.recover())
	must(t, s.rollback())
	current, err = s.read("current")
	must(t, err)
	if current.Sequence != 1 {
		t.Fatal(current)
	}
	b[20] ^= 1
	if apply(b) == nil {
		t.Fatal("accepted unsigned changes")
	}
}

func TestPackedRange(t *testing.T) {
	path := t.TempDir() + "/file"
	must(t, os.WriteFile(path+".part", []byte("abc"), 0600))
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Range") != "bytes=13-15" {
			t.Error("wrong packed offset")
		}
		w.Header().Set("Content-Range", "bytes 13-15/80")
		w.WriteHeader(206)
		w.Write([]byte("def"))
	}))
	defer server.Close()
	c := component{Pack: "runtime-0001.pack", Offset: 10, Size: 6, SHA256: "bef57ec7f53a6d40beb640a780a639c83bc29ac8a9816f1fc6c5c6dcd93c4721"}
	must(t, download(context.Background(), server.URL, path, c, ignore))
}

func TestPackageMatrix(t *testing.T) {
	for id, manager := range map[string]string{"arch": "pacman", "cachyos": "pacman", "endeavouros": "pacman", "ubuntu": "apt-get", "debian": "apt-get", "linuxmint": "apt-get", "fedora": "dnf"} {
		if got := packages(id); len(got) == 0 || got[0] != manager {
			t.Errorf("%s: %v", id, got)
		}
	}
	if packages("nixos") == nil || len(packages("nixos")) != 0 || packages("unknown") != nil {
		t.Error("incorrect declarative or unsupported platform")
	}
}

func TestCompositorCompatibility(t *testing.T) {
	prefix := strings.Repeat("a", 32) + "-"
	m := manifest{Components: []component{{Name: prefix + "hyprland-0.57", Tree: "a"}, {Name: prefix + "hyprglass-1", Tree: "b"}, {Name: prefix + "quickintosh-source-x", Tree: "c"}}}
	if len(compositorSet(m)) != 2 {
		t.Fatal("unexpected plugin grouping")
	}
}

func TestCancelBeforeSwitch(t *testing.T) {
	for _, reply := range []string{"cancel\n", ""} {
		ctx, stop, confirm := liveControl(context.Background(), strings.NewReader(reply), io.Discard)
		select {
		case <-ctx.Done():
		case <-time.After(time.Second):
			t.Fatal("helper ignored cancellation or disconnect")
		}
		if confirm(ctx, "version") != context.Canceled {
			t.Fatal("attempted switch after cancel")
		}
		stop()
	}
}

func TestDistributionDetection(t *testing.T) {
	for input, want := range map[string]string{
		"ID=nixos\nID_LIKE=arch":                      "nixos",
		"ID=arch\n":                                   "arch",
		"ID_LIKE=\"arch linux\"\nID=cachyos":          "cachyos",
		"ID='endeavouros'\nID_LIKE=arch":              "endeavouros",
		"ID=manjaro\nID_LIKE=\"linux arch\"":          "arch",
		"ID=custom\nID_LIKE=archlinux":                "custom",
		"ID_LIKE=arch":                                "unknown",
		"# ID=arch\nID=\"linuxmint\"\nID_LIKE=ubuntu": "linuxmint",
	} {
		if got := detectDistro(input); got != want {
			t.Errorf("%q yielded %q, want %q", input, got, want)
		}
	}
}
