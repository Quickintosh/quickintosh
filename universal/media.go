package main

import (
	"context"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"strings"
)

// This is set only by the private media builder. A normal release cannot
// switch feeds based on the current directory, environment or a CLI flag.
var localVersion string

type localMedia struct {
	version string
	files   http.RoundTripper
}

func (m localMedia) RoundTrip(req *http.Request) (*http.Response, error) {
	original := req.URL.String()
	prefix := releases + m.version + "/"
	asset := strings.TrimPrefix(original, prefix)
	switch {
	case original == latest+"manifest.json":
		asset = "manifest.json"
	case !strings.HasPrefix(original, prefix) || !packRE.MatchString(asset):
		return nil, fmt.Errorf("unexpected local media request")
	}
	r := req.Clone(req.Context())
	r.URL = &url.URL{Scheme: "file", Path: "/" + asset}
	res, err := m.files.RoundTrip(r)
	if err != nil {
		return nil, err
	}
	if res.StatusCode == 404 {
		res.Body.Close()
		return nil, fmt.Errorf("missing %s: run the installer from the original Quickintosh kit", asset)
	}
	return res, nil
}

func openMedia(dir string) (*os.Root, error) {
	root, err := os.OpenRoot(dir)
	if err != nil {
		return nil, err
	}
	client.Transport = localMedia{localVersion, http.NewFileTransportFS(root.FS())}
	return root, nil
}

// No host registration, package changes, login, or invocation of runtime code.
// The full check uses the same download, unpack and verification path as install.
func inspectMedia(ctx context.Context, full bool, out io.Writer) error {
	tmp, err := os.MkdirTemp("", "quickintosh-media-")
	if err != nil {
		return err
	}
	defer os.RemoveAll(tmp)
	m, data, err := fetch(ctx, tmp+"/manifest")
	if err != nil {
		return err
	}
	var packed, expanded int64
	for _, c := range m.Components {
		packed += c.Size
		expanded += c.Expanded
	}
	fmt.Fprintf(out, "Quickintosh %s · %s · %s\n%d components · %.2f GiB packed · %.2f GiB expanded\n", m.Version, distro(), graphics(), len(m.Components), float64(packed)/(1<<30), float64(expanded)/(1<<30))
	if !full {
		return nil
	}
	s := store{tmp + "/opt", tmp + "/state"}
	lock, err := s.lock()
	if err != nil {
		return err
	}
	defer lock.Close()
	err = s.install(ctx, data, func(name string, n int64) {
		if name == "@phase" {
			fmt.Fprintln(out, "phase", n)
		}
	})
	if err != nil {
		return err
	}
	active, err := s.read("current")
	if err != nil {
		return err
	}
	if err = s.checkContext(ctx, active); err != nil {
		return err
	}
	fmt.Fprintln(out, "Verified", len(active.Components), "installed components in a temporary directory.")
	return nil
}

func configureMedia() error {
	exe, err := os.Executable()
	if err != nil {
		return err
	}
	if exe == helper {
		// Keep login and local status usable after removing the media.
		// Never fetch a public release with a disposable test key.
		client.Transport = localMedia{version: localVersion, files: http.NewFileTransportFS(os.DirFS(system.base + "/current"))}
		return nil
	}
	_, err = openMedia(filepath.Join(filepath.Dir(exe), "release"))
	return err
}
