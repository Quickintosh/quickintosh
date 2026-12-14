package main

import (
	"context"
	"golang.org/x/sys/unix"
	"io"
	"os"
	"strconv"
	"syscall"
)

func cacheDir(uid int) string { return "/var/tmp/quickintosh-cache-" + strconv.Itoa(uid) }

func prefetch(ctx context.Context) error {
	current, err := system.read("current")
	if err != nil {
		return err
	}
	uid := os.Getuid()
	dir := cacheDir(uid)
	if err = os.Mkdir(dir, 0700); err != nil && !os.IsExist(err) {
		return err
	}
	st, err := os.Lstat(dir)
	if err != nil {
		return err
	}
	if !st.IsDir() || st.Mode().Perm() != 0700 || int(st.Sys().(*syscall.Stat_t).Uid) != uid {
		return os.ErrPermission
	}
	lock, err := os.OpenFile(dir+"/lock", os.O_CREATE|os.O_RDWR, 0600)
	if err != nil {
		return err
	}
	defer lock.Close()
	if err = syscall.Flock(int(lock.Fd()), syscall.LOCK_NB|syscall.LOCK_EX); err != nil {
		return err
	}
	next, _, err := fetch(ctx, dir+"/manifest")
	if err != nil || next.Sequence <= current.Sequence {
		return err
	}
	known := map[string]string{}
	for _, c := range current.Components {
		known[c.Name] = c.Tree
	}
	var missing []component
	for _, c := range next.Components {
		if known[c.Name] == c.Tree {
			continue
		}
		missing = append(missing, c)
	}
	return acquire(ctx, next.Version, dir, missing, func(string, int64) {})
}

// Import a copy, never a link. download rehashes the root-owned copy against
// the independently fetched signed manifest before opening the archive.
func importCache(dest string, c component) {
	uid, err := strconv.Atoi(os.Getenv("PKEXEC_UID"))
	if err != nil || uid <= 0 {
		return
	}
	if _, err = os.Lstat(dest); !os.IsNotExist(err) {
		return
	}
	path := cacheDir(uid) + "/" + c.SHA256 + ".tar.gz"
	fd, err := unix.Openat2(unix.AT_FDCWD, path, &unix.OpenHow{Flags: unix.O_RDONLY | unix.O_NONBLOCK | unix.O_CLOEXEC, Resolve: unix.RESOLVE_NO_SYMLINKS})
	if err != nil {
		return
	}
	src := os.NewFile(uintptr(fd), path)
	defer src.Close()
	st, err := src.Stat()
	if err != nil || !st.Mode().IsRegular() || int(st.Sys().(*syscall.Stat_t).Uid) != uid || st.Size() != c.Size {
		return
	}
	out, err := os.OpenFile(dest, os.O_CREATE|os.O_WRONLY|os.O_EXCL, 0600)
	if err != nil {
		return
	}
	defer out.Close()
	io.CopyN(out, src, c.Size)
}
