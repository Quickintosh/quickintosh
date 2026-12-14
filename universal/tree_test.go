package main

import (
	"bytes"
	"context"
	"crypto/sha256"
	"fmt"
	"os"
	"testing"
)

func TestTreeDigestAcrossFiles(t *testing.T) {
	root := t.TempDir()
	must(t, os.Chmod(root, 0755))
	want := sha256.New()
	fmt.Fprintf(want, ".%c755%cdir%c", 0, 0, 0)
	for i, n := range []int{0, 1, 32767, 32768, 32769, 131072, 1048577, 0} {
		name := fmt.Sprintf("file%d", i)
		data := bytes.Repeat([]byte{byte(i)}, n)
		must(t, os.WriteFile(root+"/"+name, data, 0644))
		must(t, os.Chmod(root+"/"+name, 0644))
		fmt.Fprintf(want, "%s%c644%c%x%c", name, 0, 0, sha256.Sum256(data), 0)
	}
	got, err := tree(root)
	must(t, err)
	if got != fmt.Sprintf("%x", want.Sum(nil)) {
		t.Fatal("tree digest changed across file boundaries")
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err = treeContext(ctx, root); err != context.Canceled {
		t.Fatalf("cancel: %v", err)
	}
}

func BenchmarkRuntimeTree(b *testing.B) {
	dir := b.TempDir()
	data := bytes.Repeat([]byte("runtime"), 512)
	for i := 0; i < 512; i++ {
		if err := os.WriteFile(fmt.Sprintf("%s/%04d", dir, i), data, 0644); err != nil {
			b.Fatal(err)
		}
	}
	b.SetBytes(512 * int64(len(data)))
	b.ReportAllocs()
	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		if _, err := tree(dir); err != nil {
			b.Fatal(err)
		}
	}
}
