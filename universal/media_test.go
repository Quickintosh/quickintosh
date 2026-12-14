package main

import (
	"io"
	"net/http"
	"os"
	"testing"
)

func TestLocalMedia(t *testing.T) {
	dir := t.TempDir()
	old := client.Transport
	defer func() { client.Transport = old }()
	f, e := openMedia(dir)
	must(t, e)
	defer f.Close()
	must(t, os.WriteFile(dir+"/runtime-0001.pack", []byte("abcdef"), 0600))
	must(t, os.Symlink("/etc/os-release", dir+"/runtime-0002.pack"))
	req, err := http.NewRequest("GET", releases+localVersion+"/runtime-0001.pack", nil)
	must(t, err)
	req.Header.Set("Range", "bytes=1-3")
	res, e := client.Do(req)
	must(t, e)
	b, e := io.ReadAll(res.Body)
	res.Body.Close()
	must(t, e)
	if res.StatusCode != 206 || string(b) != "bcd" {
		t.Fatalf("range: %d %q", res.StatusCode, b)
	}
	for _, bad := range []string{releases + localVersion + "/runtime-0002.pack", releases + localVersion + "/../runtime-0001.pack", "https://example.com/runtime-0001.pack"} {
		if res, e := client.Get(bad); e == nil {
			res.Body.Close()
			if res.StatusCode < 400 {
				t.Fatal("accepted invalid media request")
			}
		}
	}
}
