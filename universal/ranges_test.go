package main

import (
	"context"
	"crypto/sha256"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"testing"
)

func TestGroupedResume(t *testing.T) {
	dir := t.TempDir()
	var items []component
	for i, text := range []string{"abc", "def", "ghi"} {
		items = append(items, component{Name: text, Pack: "runtime-0001.pack", Offset: int64(i * 3), Size: 3, SHA256: fmt.Sprintf("%x", sha256.Sum256([]byte(text)))})
	}
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Range") != "bytes=0-8" {
			t.Error("incorrect request")
		}
		w.Header().Set("Content-Range", "bytes 0-8/9")
		w.WriteHeader(206)
		w.Write([]byte("abcd"))
	}))
	defer srv.Close()
	if fetchRange(context.Background(), srv.URL, dir, items, ignore) == nil {
		t.Fatal("incomplete payload accepted")
	}
	if hash, _ := hashFile(archivePath(dir, items[0])); hash != items[0].SHA256 {
		t.Fatal("lost verified member")
	}
	if part, _ := os.ReadFile(archivePath(dir, items[1]) + ".part"); string(part) != "d" {
		t.Fatal("lost partial download")
	}
	if _, e := os.Stat(archivePath(dir, items[2])); !os.IsNotExist(e) {
		t.Fatal("unexpected third component")
	}
}
