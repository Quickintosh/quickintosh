package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"
)

// Session-local link for apps and the shell. Hyprland and its original
// environment are pinned to the immutable bundle until the next login.
func desktopPath() string {
	return filepath.Join(os.Getenv("XDG_RUNTIME_DIR"), "quickintosh-desktop")
}
func compositorSet(m manifest) map[string]string {
	result := make(map[string]string)
	for _, c := range m.Components {
		if len(c.Name) > 33 && c.Name[33:] == "hyprland-config" {
			continue
		}
		for _, p := range []string{"hyprland-", "hypr-canvas-", "quickintosh-dynamic-cursors-", "hyprglass-", "hyprimate-", "quickintosh-geometry-", "hyprutils-", "aquamarine-"} {
			if len(c.Name) > 33 && strings.HasPrefix(c.Name[33:], p) {
				result[c.Name] = c.Tree
			}
		}
	}
	return result
}
func shellCommand(ctx context.Context, bin string, args ...string) error {
	cmd := exec.CommandContext(ctx, bin+"/rice-shell", args...)
	cmd.Stderr = os.Stderr
	return cmd.Run()
}

// The Settings process cannot reliably signal a helper after pkexec changes
// its uid. Use one bounded input reader for cancellation and the final reply.
func liveControl(parent context.Context, in io.Reader, out io.Writer) (context.Context, context.CancelFunc, func(context.Context, string) error) {
	ctx, cancel := context.WithCancel(parent)
	done := make(chan bool, 1)
	go func() {
		var reply string
		_, err := fmt.Fscanln(io.LimitReader(in, 128), &reply)
		if err != nil || reply == "cancel" {
			cancel()
			return
		}
		done <- reply == "ready"
	}()
	confirm := func(ctx context.Context, version string) error {
		ctx, stop := context.WithTimeout(ctx, 2*time.Minute)
		defer stop()
		if err := ctx.Err(); err != nil {
			return err
		}
		if _, err := fmt.Fprintln(out, "@try", version); err != nil {
			return err
		}
		select {
		case <-ctx.Done():
			return ctx.Err()
		case ok := <-done:
			if !ok {
				return errors.New("session did not confirm the update")
			}
			return nil
		}
	}
	return ctx, cancel, confirm
}

func apply(ctx context.Context, version string) error {
	if os.Geteuid() == 0 || os.Getenv("QUICKINTOSH_PORTABLE") != "1" || os.Getenv("HYPRLAND_INSTANCE_SIGNATURE") == "" {
		return errors.New("apply requires a Quickintosh session")
	}
	path := desktopPath()
	lock, err := os.OpenFile(path+".lock", os.O_CREATE|os.O_RDWR, 0600)
	if err != nil {
		return err
	}
	defer lock.Close()
	if err = syscall.Flock(int(lock.Fd()), syscall.LOCK_EX|syscall.LOCK_NB); err != nil {
		return err
	}
	previous, err := os.Readlink(path)
	if err != nil {
		return err
	}
	var m manifest
	if version == "" {
		m, err = system.read("current")
	} else {
		data, e := os.ReadFile(system.state + "/manifests/" + version + ".json")
		if e != nil {
			return e
		}
		m, err = verify(data)
		if err == nil && m.Version != version {
			return errors.New("wrong candidate version")
		}
	}
	if err != nil {
		return err
	}
	target := "/opt/qi-rt/" + m.Bundle
	if previous == target {
		return nil
	}
	bin := path + "/runtime/bin"
	if os.Getenv("QUICKINTOSH_BIN") != bin {
		return errors.New("invalid session environment")
	}
	probe, cancel := context.WithTimeout(ctx, 5*time.Second)
	defer cancel()
	state, err := exec.CommandContext(probe, bin+"/quickintosh", "ipc", "call", "rice", "state").Output()
	var status struct{ Locked *bool }
	if err != nil || json.Unmarshal(state, &status) != nil || status.Locked == nil || *status.Locked {
		return errors.New("changes pending until the next unlocked session")
	}
	config, err := prepareConfig(target, m, bin)
	if err != nil {
		return err
	}
	defer config.cleanup()
	if err = link(target, path); err != nil {
		return err
	}
	if err = config.activate(ctx); err == nil {
		err = shellCommand(ctx, bin, "restart")
	}
	if err != nil {
		if restore := link(previous, path); restore != nil {
			return errors.Join(err, restore)
		}
		recoverCtx, stop := context.WithTimeout(context.Background(), 45*time.Second)
		defer stop()
		return errors.Join(fmt.Errorf("new shell failed: %w", err), config.restore(recoverCtx), shellCommand(recoverCtx, bin, "restart"))
	}
	return nil
}
