package main

import (
	"context"
	"crypto/ed25519"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"time"
)

const latest = "https://github.com/Quickintosh/quickintosh/releases/latest/download/"
const releases = "https://github.com/Quickintosh/quickintosh/releases/download/"

var publicKey string // pinned by the release builder, never taken from the feed
var client = &http.Client{Timeout: 30 * time.Minute}

type component struct {
	Pack     string
	Offset   int64
	Name     string
	SHA256   string
	Size     int64
	Expanded int64
	Tree     string
}
type manifest struct {
	Version, Bundle, Notes, Commit string
	Sequence                       int64
	Components                     []component
}
type envelope struct{ Payload, Signature []byte }

func (c component) asset() string {
	if c.Pack != "" {
		return c.Pack
	}
	return c.SHA256 + ".tar.gz"
}

var packRE = regexp.MustCompile("^runtime-[0-9]{4}[.]pack$")
var digestRE = regexp.MustCompile("^[0-9a-f]{64}$")
var nameRE = regexp.MustCompile("^[a-z0-9]{32}-[A-Za-z0-9+._?=-]+$")
var versionRE = regexp.MustCompile("^[0-9]{4}[.][0-9]{2}[.][0-9]{2}[.][1-9][0-9]{0,15}$")

func verify(data []byte) (m manifest, err error) {
	key, e := base64.StdEncoding.DecodeString(publicKey)
	var env envelope
	if e != nil || len(key) != ed25519.PublicKeySize || json.Unmarshal(data, &env) != nil || !ed25519.Verify(key, env.Payload, env.Signature) {
		return m, errors.New("invalid release signature or missing pinned key")
	}
	if err = json.Unmarshal(env.Payload, &m); err != nil {
		return
	}
	if !versionRE.MatchString(m.Version) || m.Sequence <= 0 || len(m.Components) > 20000 {
		return m, errors.New("invalid version")
	}
	seen := map[string]bool{}
	for _, c := range m.Components {
		if (c.Pack != "" && !packRE.MatchString(c.Pack)) || c.Offset < 0 || c.Offset > 2<<30 || (c.Pack == "" && c.Offset != 0) || seen[c.Name] || !nameRE.MatchString(c.Name) || !digestRE.MatchString(c.SHA256) || !digestRE.MatchString(c.Tree) || c.Size <= 0 || c.Size > 2<<30 || c.Expanded < 0 || c.Expanded > 64<<30 {
			return m, errors.New("invalid component: " + c.Name)
		}
		seen[c.Name] = true
	}
	if !seen[m.Bundle] {
		return m, errors.New("missing desktop bundle")
	}
	return
}
func syncDir(path string) error {
	d, err := os.Open(path)
	if err != nil {
		return err
	}
	defer d.Close()
	return d.Sync()
}
func atomic(path string, b []byte, mode os.FileMode) error {
	dir := filepath.Dir(path)
	f, err := os.CreateTemp(dir, ".pending-")
	if err != nil {
		return err
	}
	defer os.Remove(f.Name())
	if _, err = f.Write(b); err == nil {
		err = f.Chmod(mode)
	}
	if err == nil {
		err = f.Sync()
	}
	if e := f.Close(); err == nil {
		err = e
	}
	if err == nil {
		err = os.Rename(f.Name(), path)
	}
	if err != nil {
		return err
	}
	return syncDir(dir)
}
func fetch(ctx context.Context, cache string) (m manifest, data []byte, err error) {
	req, err := http.NewRequestWithContext(ctx, "GET", latest+"manifest.json", nil)
	if err != nil {
		return
	}
	tag, _ := os.ReadFile(cache + ".etag")
	if len(tag) > 0 {
		req.Header.Set("If-None-Match", string(tag))
	}
	res, err := client.Do(req)
	if err != nil {
		return
	}
	defer res.Body.Close()
	switch res.StatusCode {
	case 304:
		data, err = os.ReadFile(cache)
	case 200:
		data, err = io.ReadAll(io.LimitReader(res.Body, 16<<20))
	default:
		err = errors.New(res.Status)
	}
	if err != nil {
		return
	}
	m, err = verify(data)
	if err != nil {
		os.Remove(cache + ".etag")
		return
	}
	if res.StatusCode == 200 {
		if err = atomic(cache, data, 0600); err == nil {
			err = atomic(cache+".etag", []byte(res.Header.Get("ETag")), 0600)
		}
	}
	return
}
func hashFile(path string) (string, error) {
	f, err := os.Open(path)
	if err != nil {
		return "", err
	}
	defer f.Close()
	h := sha256.New()
	_, err = io.Copy(h, f)
	return hex.EncodeToString(h.Sum(nil)), err
}

type progress func(string, int64)

func download(ctx context.Context, url, path string, c component, report progress) error {
	if hash, _ := hashFile(path); hash == c.SHA256 {
		report("@cached:"+c.Name, c.Size)
		return nil
	}
	part := path + ".part"
	var offset int64
	if st, e := os.Stat(part); e == nil {
		offset = st.Size()
	}
	if offset >= c.Size {
		if offset == c.Size {
			if hash, _ := hashFile(part); hash == c.SHA256 {
				report("@cached:"+c.Name, c.Size)
				return os.Rename(part, path)
			}
		}
		offset = 0
	}
	req, err := http.NewRequestWithContext(ctx, "GET", url, nil)
	if err != nil {
		return err
	}
	req.Header.Set("Accept-Encoding", "identity")
	if c.Pack != "" {
		req.Header.Set("Range", fmt.Sprintf("bytes=%d-%d", c.Offset+offset, c.Offset+c.Size-1))
	} else if offset > 0 {
		req.Header.Set("Range", fmt.Sprintf("bytes=%d-", offset))
	}
	res, err := client.Do(req)
	if err != nil {
		return err
	}
	defer res.Body.Close()
	flags := os.O_CREATE | os.O_WRONLY
	switch res.StatusCode {
	case 206:
		if !strings.HasPrefix(res.Header.Get("Content-Range"), fmt.Sprintf("bytes %d-", c.Offset+offset)) {
			return errors.New("incorrect range")
		}
		if offset == 0 {
			flags |= os.O_TRUNC
		} else {
			flags |= os.O_APPEND
		}
	case 200:
		if c.Pack != "" {
			return errors.New("release server ignored range")
		}
		offset = 0
		flags |= os.O_TRUNC
	default:
		return errors.New(res.Status)
	}
	f, err := os.OpenFile(part, flags, 0600)
	if err != nil {
		return err
	}
	report("@cached:"+c.Name, offset)
	reader := io.LimitReader(res.Body, c.Size-offset+1)
	var n int64
	for err == nil {
		var count int64
		count, err = io.CopyN(f, reader, 256<<10)
		n += count
		report(c.Name, count)
	}
	if err == io.EOF {
		err = f.Sync()
	}
	if e := f.Close(); err == nil {
		err = e
	}
	if err != nil {
		return err
	}
	if n+offset < c.Size {
		return io.ErrUnexpectedEOF
	}
	if hash, e := hashFile(part); e != nil || hash != c.SHA256 || n+offset != c.Size {
		os.Remove(part)
		return errors.New("SHA-256 mismatch: " + c.Name)
	}
	if err = os.Rename(part, path); err != nil {
		return err
	}
	return syncDir(filepath.Dir(path))
}
