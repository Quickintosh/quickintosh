package main

import (
	"context"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"strings"
	"time"

	"golang.org/x/sys/unix"
)

type configChange struct {
	staged, active, ctl string
	switched            bool
}

func prepareConfig(target string, candidate manifest, bin string) (*configChange, error) {
	c := &configChange{}
	login := os.Getenv("QUICKINTOSH_LOGIN_VERSION")
	if !versionRE.MatchString(login) {
		return c, nil
	}
	running, err := system.read("releases/" + login)
	if err != nil || !reflect.DeepEqual(compositorSet(running), compositorSet(candidate)) {
		return c, nil
	}
	run := os.Getenv("XDG_RUNTIME_DIR")
	if !filepath.IsAbs(run) {
		return nil, os.ErrInvalid
	}
	home, err := os.UserHomeDir()
	if err != nil {
		return nil, err
	}
	c.active = run + "/quickintosh-" + login
	c.ctl = "/opt/qi-rt/" + running.Bundle + "/runtime/bin/hyprctl"
	c.staged, err = os.MkdirTemp(run, ".quickintosh-config-")
	if err != nil {
		return nil, err
	}
	if err = renderConfig(target, c.active, c.staged, home, bin); err != nil {
		c.cleanup()
		return nil, err
	}
	old, err := tree(c.active)
	if err != nil {
		c.cleanup()
		return nil, err
	}
	next, err := tree(c.staged)
	if err != nil {
		c.cleanup()
		return nil, err
	}
	if old == next {
		c.cleanup()
		c.staged = ""
	}
	return c, nil
}
func (c *configChange) cleanup() {
	if c.staged != "" {
		os.RemoveAll(c.staged)
	}
}
func (c *configChange) activate(ctx context.Context) error {
	if c.staged == "" {
		return nil
	}
	if err := unix.Renameat2(unix.AT_FDCWD, c.staged, unix.AT_FDCWD, c.active, unix.RENAME_EXCHANGE); err != nil {
		// Never delete the previous configuration if recovery could not swap it back.
		if c.switched {
			c.staged = ""
		}
		return err
	}
	c.switched = !c.switched
	probe, stop := context.WithTimeout(ctx, 15*time.Second)
	defer stop()
	for _, op := range []string{"reload", "configerrors"} {
		data, err := exec.CommandContext(probe, c.ctl, op).CombinedOutput()
		if err != nil {
			return fmt.Errorf("hyprctl %s: %w: %s", op, err, data)
		}
		if op == "configerrors" && strings.TrimSpace(string(data)) != "" {
			return fmt.Errorf("configuration rejected: %s", data)
		}
	}
	return nil
}
func (c *configChange) restore(ctx context.Context) error {
	if !c.switched {
		return nil
	}
	return c.activate(ctx)
}
