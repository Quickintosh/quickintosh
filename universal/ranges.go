package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"io"
	"net/http"
	"os"
	"strings"
)

func archivePath(dir string, c component) string { return dir + "/" + c.SHA256 + ".tar.gz" }

// Separate partial and cached components from contiguous missing ranges.
// A dropped connection leaves verified members intact and one resumable part.
func acquire(ctx context.Context, version, dir string, items []component, report progress) error {
	for len(items) > 0 {
		if err := ctx.Err(); err != nil {
			return err
		}
		c := items[0]
		file := archivePath(dir, c)
		url := releases + version + "/" + c.asset()
		end := contiguousMissing(dir, items)
		if end < 2 {
			if err := download(ctx, url, file, c, report); err != nil {
				return err
			}
			items = items[1:]
			continue
		}
		if err := fetchRange(ctx, url, dir, items[:end], report); err != nil {
			return err
		}
		items = items[end:]
	}
	return nil
}

func contiguousMissing(dir string, items []component) int {
	c := items[0]
	end := 0
	for i, item := range items {
		path := archivePath(dir, item)
		if c.Pack == "" || item.Pack != c.Pack {
			break
		}
		if i > 0 && items[i-1].Offset+items[i-1].Size != item.Offset {
			break
		}
		if _, e := os.Stat(path); !os.IsNotExist(e) {
			break
		}
		if _, e := os.Stat(path + ".part"); !os.IsNotExist(e) {
			break
		}
		end++
	}
	return end
}

func fetchRange(ctx context.Context, url, dir string, group []component, report progress) error {
	req, err := http.NewRequestWithContext(ctx, "GET", url, nil)
	if err != nil {
		return err
	}
	last := group[len(group)-1]
	span := fmt.Sprintf("%d-%d", group[0].Offset, last.Offset+last.Size-1)
	req.Header.Set("Range", "bytes="+span)
	req.Header.Set("Accept-Encoding", "identity")
	res, err := client.Do(req)
	if err != nil {
		return err
	}
	defer res.Body.Close()
	if res.StatusCode != 206 || !strings.HasPrefix(res.Header.Get("Content-Range"), "bytes "+span+"/") {
		return fmt.Errorf("invalid release range response %s for %s", res.Status, span)
	}
	for _, c := range group {
		if err := saveMember(res.Body, dir, c, report); err != nil {
			return err
		}
	}
	return syncDir(dir)
}
func saveMember(src io.Reader, dir string, c component, report progress) error {
	path := archivePath(dir, c)
	part := path + ".part"
	out, err := os.OpenFile(part, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if err != nil {
		return err
	}
	hash := sha256.New()
	dest := io.MultiWriter(out, hash)
	for left := c.Size; left > 0; {
		n, e := io.CopyN(dest, src, min(left, 256<<10))
		report(c.Name, n)
		left -= n
		if e != nil {
			out.Close()
			return e
		}
	}
	if err = out.Close(); err != nil {
		return err
	}
	if hex.EncodeToString(hash.Sum(nil)) != c.SHA256 {
		os.Remove(part)
		return fmt.Errorf("SHA-256 mismatch: %s", c.Name)
	}
	return os.Rename(part, path)
}
