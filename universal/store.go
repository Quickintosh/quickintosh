package main

import (
	"archive/tar"
	"compress/gzip"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"golang.org/x/sys/unix"
	"io"
	"io/fs"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"syscall"
)

type store struct{ base, state string }

var system = store{"/opt/quickintosh", "/var/lib/quickintosh"}

func tree(path string) (string, error) {
	return treeContext(context.Background(), path)
}

func treeContext(ctx context.Context, path string) (string, error) {
	h := sha256.New()
	// A desktop tree contains many small icons. Reuse one buffer and digest
	// per traversal while still reading every byte on every verification.
	digest := sha256.New()
	var buf []byte
	hashRegular := func(p string) (string, error) {
		f, err := os.Open(p)
		if err != nil {
			return "", err
		}
		defer f.Close()
		if buf == nil {
			buf = make([]byte, 64<<10)
		}
		digest.Reset()
		for {
			if err := ctx.Err(); err != nil {
				return "", err
			}
			n, err := f.Read(buf)
			if n > 0 {
				digest.Write(buf[:n])
			}
			if err == io.EOF {
				return hex.EncodeToString(digest.Sum(nil)), nil
			}
			if err != nil {
				return "", err
			}
		}
	}
	err := filepath.WalkDir(path, func(p string, d fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if err := ctx.Err(); err != nil {
			return err
		}
		rel, err := filepath.Rel(path, p)
		if err != nil {
			return err
		}
		info, err := d.Info()
		if err != nil {
			return err
		}
		var value string
		switch {
		case d.Type()&os.ModeSymlink != 0:
			value, err = os.Readlink(p)
		case d.IsDir():
			value = "dir"
		case d.Type().IsRegular():
			value, err = hashRegular(p)
		default:
			return errors.New("unexpected file: " + p)
		}
		fmt.Fprintf(h, "%s\x00%o\x00%s\x00", rel, info.Mode().Perm(), value)
		return err
	})
	return hex.EncodeToString(h.Sum(nil)), err
}
func extract(archive, dir string, c component) error {
	f, err := os.Open(archive)
	if err != nil {
		return err
	}
	defer f.Close()
	gz, err := gzip.NewReader(f)
	if err != nil {
		return err
	}
	defer gz.Close()
	root, err := os.OpenRoot(dir)
	if err != nil {
		return err
	}
	defer root.Close()
	tr := tar.NewReader(gz)
	left := c.Expanded
	for {
		hdr, err := tr.Next()
		if err == io.EOF {
			break
		}
		if err != nil {
			return err
		}
		name := strings.TrimSuffix(hdr.Name, "/")
		if !filepath.IsLocal(name) || filepath.Clean(name) != name || strings.Split(name, "/")[0] != c.Name {
			return errors.New("invalid archive path")
		}
		switch hdr.Typeflag {
		case tar.TypeDir:
			err = root.Mkdir(name, 0755)
		case tar.TypeSymlink:
			err = root.Symlink(hdr.Linkname, name)
		case tar.TypeReg:
			if hdr.Size > left {
				return errors.New("archive exceeds signed size")
			}
			left -= hdr.Size
			var file *os.File
			file, err = root.OpenFile(name, os.O_CREATE|os.O_WRONLY|os.O_EXCL, os.FileMode(hdr.Mode)&0755)
			if err != nil {
				return err
			}
			_, err = io.Copy(file, tr)
			if e := file.Close(); err == nil {
				err = e
			}
		default:
			return errors.New("unsupported tar entry")
		}
		if err != nil {
			return err
		}
	}
	if left != 0 {
		return errors.New("incomplete component")
	}
	hash, err := tree(filepath.Join(dir, c.Name))
	if err != nil {
		return err
	}
	if hash != c.Tree {
		return errors.New("installed tree mismatch: " + c.Name)
	}
	return nil
}
func (s store) lock() (*os.File, error) {
	for _, dir := range []string{s.base, s.base + "/runtime", s.base + "/releases", s.base + "/bin", s.state, s.state + "/downloads", s.state + "/manifests", s.state + "/transactions"} {
		if err := os.MkdirAll(dir, 0755); err != nil {
			return nil, err
		}
	}
	f, err := os.OpenFile(s.state+"/transactions/lock", os.O_CREATE|os.O_RDWR, 0600)
	if err != nil {
		return nil, err
	}
	if err = syscall.Flock(int(f.Fd()), syscall.LOCK_EX|syscall.LOCK_NB); err != nil {
		f.Close()
		return nil, errors.New("another transaction is active")
	}
	if err = s.recover(); err != nil {
		f.Close()
		return nil, err
	}
	return f, nil
}

// current is the commit point. If a crash occurred between the two link
// renames, restore the prior rollback target on the next locked operation.
func (s store) recover() error {
	journal := s.state + "/transactions/previous"
	data, err := os.ReadFile(journal)
	if os.IsNotExist(err) {
		return nil
	}
	if err != nil {
		return err
	}
	current, err := os.Readlink(s.base + "/current")
	if err != nil {
		return err
	}
	previous, err := os.Readlink(s.base + "/previous")
	if err != nil && !os.IsNotExist(err) {
		return err
	}
	if previous == current {
		if len(data) == 0 {
			err = os.Remove(s.base + "/previous")
		} else {
			if !strings.HasPrefix(string(data), "releases/") || !versionRE.MatchString(strings.TrimPrefix(string(data), "releases/")) {
				return errors.New("invalid transaction journal")
			}
			err = link(string(data), s.base+"/previous")
		}
		if err != nil {
			return err
		}
	}
	if err = os.Remove(journal); err != nil {
		return err
	}
	return syncDir(filepath.Dir(journal))
}
func (s store) read(which string) (manifest, error) {
	b, err := os.ReadFile(s.base + "/" + which + "/manifest.json")
	if err != nil {
		return manifest{}, err
	}
	return verify(b)
}

// Restore a damaged release index only from the independently stored,
// signed copy of the exact version referenced by current.
func (s store) repairIndex() ([]byte, error) {
	target, err := os.Readlink(s.base + "/current")
	if err != nil {
		return nil, err
	}
	version, ok := strings.CutPrefix(target, "releases/")
	if !ok || !versionRE.MatchString(version) {
		return nil, errors.New("invalid release pointer")
	}
	path := s.base + "/" + target + "/manifest.json"
	data, err := os.ReadFile(path)
	if err == nil {
		if current, e := verify(data); e == nil && current.Version == version {
			return data, nil
		}
	}
	backup, err := os.ReadFile(s.state + "/manifests/" + version + ".json")
	if err != nil {
		return nil, err
	}
	m, err := verify(backup)
	if err != nil {
		return nil, err
	}
	if m.Version != version {
		return nil, errors.New("backup version mismatch")
	}
	if err = atomic(path, backup, 0644); err != nil {
		return nil, err
	}
	return backup, nil
}

func (s store) check(m manifest) error {
	return s.checkContext(context.Background(), m)
}
func (s store) checkContext(ctx context.Context, m manifest) error {
	for _, c := range m.Components {
		if h, err := treeContext(ctx, s.base+"/runtime/"+c.Name); err != nil || h != c.Tree {
			if ctx.Err() != nil {
				return ctx.Err()
			}
			return fmt.Errorf("damaged component %s", c.Name)
		}
	}
	return nil
}
func link(target, path string) error {
	tmp := path + ".new"
	if _, err := os.Readlink(tmp); err == nil {
		if err = os.Remove(tmp); err != nil {
			return err
		}
	}
	if err := os.Symlink(target, tmp); err != nil {
		return err
	}
	if err := os.Rename(tmp, path); err != nil {
		return err
	}
	return syncDir(filepath.Dir(path))
}
func (s store) activate(m manifest, data []byte) error {
	dir := s.base + "/releases/" + m.Version
	if err := os.MkdirAll(dir, 0755); err != nil {
		return err
	}
	if err := link("../../runtime/"+m.Bundle, dir+"/desktop"); err != nil {
		return err
	}
	if err := atomic(dir+"/manifest.json", data, 0644); err != nil {
		return err
	}
	if err := syncDir(s.base + "/releases"); err != nil {
		return err
	}
	next := "releases/" + m.Version
	current := s.base + "/current"
	old, err := os.Readlink(current)
	if err == nil && old == next {
		return nil
	}
	if err != nil && !os.IsNotExist(err) {
		return err
	}
	if old != "" {
		before, e := os.Readlink(s.base + "/previous")
		if e != nil && !os.IsNotExist(e) {
			return e
		}
		if err = atomic(s.state+"/transactions/previous", []byte(before), 0600); err != nil {
			return err
		}
		if err = link(old, s.base+"/previous"); err != nil {
			return err
		}
	}
	if err = link(next, current); err != nil {
		return err
	}
	return s.recover()
}
func (s store) rollback() error {
	return s.rollbackChecked(context.Background(), nil)
}
func (s store) rollbackChecked(ctx context.Context, probe func(context.Context, string) error) error {
	m, err := s.read("previous")
	if err != nil {
		return err
	}
	if err = s.checkContext(ctx, m); err != nil {
		return err
	}
	if probe != nil {
		if err := probe(ctx, m.Version); err != nil {
			return err
		}
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	if err = unix.Renameat2(unix.AT_FDCWD, s.base+"/current", unix.AT_FDCWD, s.base+"/previous", unix.RENAME_EXCHANGE); err != nil {
		return err
	}
	return syncDir(s.base)
}
func (s store) install(ctx context.Context, data []byte, report progress) error {
	return s.installChecked(ctx, data, report, nil)
}

// Run the unprivileged session probe while holding the transaction lock.
// The signed candidate is staged but current and previous still point at
// the known releases until the shell reports successful activation.
func (s store) installChecked(ctx context.Context, data []byte, report progress, probe func(context.Context, string) error) error {
	m, err := verify(data)
	if err != nil {
		return err
	}
	old, e := s.read("current")
	if e != nil && !os.IsNotExist(e) {
		return e
	}
	if old.Sequence > m.Sequence || (old.Sequence == m.Sequence && old.Version != m.Version) || (old.Sequence != m.Sequence && old.Version == m.Version) {
		return errors.New("stale release")
	}
	if saved, e := os.ReadFile(s.state + "/manifests/" + m.Version + ".json"); e == nil {
		past, e := verify(saved)
		if e == nil && !reflect.DeepEqual(past, m) {
			return errors.New("version already assigned")
		}
	} else if !os.IsNotExist(e) {
		return e
	}
	known := map[string]string{}
	for _, v := range []string{"current", "previous"} {
		local, _ := s.read(v)
		for _, c := range local.Components {
			known[c.Name] = c.Tree
		}
	}
	var total, space int64
	var missing []component
	if probe != nil {
		report("@verify-total", int64(len(m.Components)))
	}
	for i, c := range m.Components {
		if err := ctx.Err(); err != nil {
			return err
		}
		if known[c.Name] != "" && known[c.Name] != c.Tree {
			return errors.New("immutable component changed: " + c.Name)
		}
		hash, scanErr := treeContext(ctx, s.base+"/runtime/"+c.Name)
		if err := ctx.Err(); err != nil {
			return err
		}
		if probe != nil && (i+1)*100/len(m.Components) != i*100/len(m.Components) {
			report("@verified", int64(i+1))
		}
		if scanErr == nil && hash == c.Tree {
			continue
		}
		missing = append(missing, c)
		total += c.Size
		space += c.Expanded
	}
	report("@phase", 3)
	report("", total)
	dir := s.state + "/downloads"
	runtimeDir := s.base + "/runtime"
	for path, need := range map[string]int64{runtimeDir: space, dir: total} {
		var st syscall.Statfs_t
		if err = syscall.Statfs(path, &st); err != nil {
			return err
		}
		var other syscall.Statfs_t
		if err = syscall.Statfs(runtimeDir, &other); err != nil {
			return err
		}
		if path == dir && st.Fsid == other.Fsid {
			need += space
		}
		if int64(st.Bavail)*st.Bsize < need+64<<20 {
			return errors.New("insufficient space: " + path)
		}
	}
	for _, c := range missing {
		importCache(archivePath(dir, c), c)
	}
	if err = acquire(ctx, m.Version, dir, missing, report); err != nil {
		return err
	}
	report("@phase", 4)
	report("@extract-total", space)
	for _, c := range missing {
		if err = ctx.Err(); err != nil {
			return err
		}
		file := archivePath(dir, c)
		if err = s.unpack(file, c); err != nil {
			return err
		}
		report("@unpacked:"+c.Name, c.Expanded)
	}
	if err = ctx.Err(); err != nil {
		return err
	}
	if len(missing) > 0 {
		root, err := os.Open(s.base + "/runtime")
		if err != nil {
			return err
		}
		defer root.Close()
		if err = unix.Syncfs(int(root.Fd())); err != nil {
			return err
		}
	}
	if err = atomic(s.state+"/manifests/"+m.Version+".json", data, 0644); err != nil {
		return err
	}
	report("@phase", 5)
	if probe != nil && old.Version != m.Version {
		if err = probe(ctx, m.Version); err != nil {
			return err
		}
	}
	if err = ctx.Err(); err != nil {
		return err
	}
	return s.activate(m, data)
}
func (s store) unpack(file string, c component) error {
	tmp, err := os.MkdirTemp(s.base+"/runtime", ".stage-")
	if err != nil {
		return err
	}
	defer os.RemoveAll(tmp)
	if err = extract(file, tmp, c); err != nil {
		return err
	}
	dest := s.base + "/runtime/" + c.Name
	if _, err = os.Lstat(dest); err == nil {
		err = unix.Renameat2(unix.AT_FDCWD, tmp+"/"+c.Name, unix.AT_FDCWD, dest, unix.RENAME_EXCHANGE)
	} else if os.IsNotExist(err) {
		err = os.Rename(tmp+"/"+c.Name, dest)
	}
	if err != nil {
		return err
	}
	return syncDir(s.base + "/runtime")
}
