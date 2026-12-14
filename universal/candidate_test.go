package main

import (
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"encoding/base64"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	counter "sync/atomic"
	"testing"
)

type route func(*http.Request) (*http.Response, error)

func (r route) RoundTrip(q *http.Request) (*http.Response, error) { return r(q) }

// Exercise the production installer and HTTP range client with real packed
// components. Only the server and the install roots are redirected.
func TestPackedCandidate(t *testing.T) {
	dir := os.Getenv("QI_TEST_CANDIDATE")
	if dir == "" {
		t.Skip("set QI_TEST_CANDIDATE to the build directory containing payload and release/")
	}
	payload, e := os.ReadFile(filepath.Join(dir, "payload"))
	must(t, e)
	pub, key, e := ed25519.GenerateKey(rand.Reader)
	must(t, e)
	data, e := json.Marshal(envelope{payload, ed25519.Sign(key, payload)})
	must(t, e)
	oldKey := publicKey
	oldClient := client
	defer func() { publicKey = oldKey; client = oldClient }()
	publicKey = base64.StdEncoding.EncodeToString(pub)
	m, e := verify(data)
	must(t, e)
	var requests counter.Int64
	files := http.FileServer(http.Dir(filepath.Join(dir, "release")))
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/latest/download/manifest.json" {
			w.Header().Set("ETag", `"first"`)
			if r.Header.Get("If-None-Match") == `"first"` {
				w.WriteHeader(304)
				return
			}
			w.Write(data)
			return
		}
		requests.Add(1)
		if r.Header.Get("Range") == "" {
			t.Error("missing range")
		}
		http.StripPrefix("/download/"+m.Version, files).ServeHTTP(w, r)
	}))
	defer srv.Close()
	local, e := url.Parse(srv.URL)
	must(t, e)
	client = &http.Client{Transport: route(func(req *http.Request) (*http.Response, error) {
		r := req.Clone(req.Context())
		if r.URL.Host != "github.com" || !strings.HasPrefix(r.URL.Path, "/Quickintosh/quickintosh/releases/") {
			t.Fatal("unexpected source", r.URL)
		}
		r.URL.Host = local.Host
		r.URL.Scheme = local.Scheme
		r.URL.Path = strings.TrimPrefix(r.URL.Path, "/Quickintosh/quickintosh/releases")
		return http.DefaultTransport.RoundTrip(r)
	})}
	base := t.TempDir()
	s := store{base + "/opt", base + "/state"}
	lock, e := s.lock()
	must(t, e)
	defer lock.Close()
	packs := map[string]bool{}
	for _, c := range m.Components {
		packs[c.asset()] = true
	}
	for i := 0; i < 2; i++ {
		_, blob, e := fetch(context.Background(), s.state+"/latest")
		must(t, e)
		must(t, s.install(context.Background(), blob, ignore))
		installed, e := s.read("current")
		must(t, e)
		must(t, s.check(installed))
		if requests.Load() != int64(len(packs)) {
			t.Fatalf("requests %d, expected %d", requests.Load(), len(packs))
		}
		t.Logf("pass %d verified %d components, %d cumulative range requests", i+1, len(m.Components), requests.Load())
	}
}

// Validate the actual transfer plan without copying or extracting the runtime.
// A fresh install should require exactly one HTTP range per release asset.
func TestCandidateRanges(t *testing.T) {
	dir := os.Getenv("QI_TEST_CANDIDATE")
	if dir == "" {
		t.Skip("requires a packed candidate")
	}
	payload, err := os.ReadFile(filepath.Join(dir, "payload"))
	must(t, err)
	var m manifest
	must(t, json.Unmarshal(payload, &m))
	if len(m.Components) == 0 {
		t.Fatal("empty candidate")
	}
	empty := t.TempDir()
	seen := map[string]bool{}
	for rest := m.Components; len(rest) > 0; {
		n := contiguousMissing(empty, rest)
		first := rest[0]
		if n == 0 || first.Offset != 0 || seen[first.Pack] {
			t.Fatalf("split or incomplete pack %s at %d", first.Pack, first.Offset)
		}
		seen[first.Pack] = true
		last := rest[n-1]
		st, err := os.Stat(filepath.Join(dir, "release", first.Pack))
		must(t, err)
		if st.Size() != last.Offset+last.Size {
			t.Fatalf("uncovered bytes in %s", first.Pack)
		}
		rest = rest[n:]
	}
	t.Logf("%d components, %d contiguous ranges", len(m.Components), len(seen))
}
