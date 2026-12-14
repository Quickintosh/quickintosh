package main

import (
	"context"
	"os"
	"strings"
	"testing"
)

func TestConfigRecovery(t *testing.T) {
	root := t.TempDir()
	c := configChange{active: root + "/active", staged: root + "/stage", ctl: root + "/ctl"}
	for _, p := range []string{c.active, c.staged} {
		must(t, os.Mkdir(p, 0700))
	}
	must(t, os.WriteFile(c.active+"/config", []byte("old"), 0600))
	must(t, os.WriteFile(c.staged+"/config", []byte("bad"), 0600))
	must(t, os.WriteFile(c.ctl, []byte("#!/bin/sh\nif [ \"$1\" = configerrors ] && grep -q bad '"+c.active+"/config'; then echo rejected; fi\n"), 0700))
	if c.activate(context.Background()) == nil {
		t.Fatal("invalid configuration accepted")
	}
	must(t, c.restore(context.Background()))
	c.cleanup()
	data, err := os.ReadFile(c.active + "/config")
	must(t, err)
	if string(data) != "old" {
		t.Fatal("lost prior config")
	}
}
func TestPluginPinning(t *testing.T) {
	m := manifest{}
	for _, name := range []string{"hyprland-config", "hypr-canvas-1", "quickintosh-dynamic-cursors-2"} {
		m.Components = append(m.Components, component{Name: strings.Repeat("a", 32) + "-" + name})
	}
	if len(compositorSet(m)) != 2 {
		t.Fatal(compositorSet(m))
	}
}

func TestPortableHyprIncludes(t *testing.T) {
	src, dest := t.TempDir(), t.TempDir()
	for _, d := range []string{"/hypr", "/scripts"} {
		must(t, os.Mkdir(src+d, 0700))
	}
	lua := `dofile(os.getenv("HOME").."/.config/hypr/cursor-locate.lua")
local remember = dofile(os.getenv("HOME") .. "/.config/hypr/remember-floating.lua")`
	must(t, os.WriteFile(src+"/hypr/hyprland.lua", []byte(lua), 0600))
	must(t, renderConfig(src, dest, dest, "/home/guest", dest+"/bin"))
	b, err := os.ReadFile(dest + "/hypr/hyprland.lua")
	must(t, err)
	for _, name := range []string{"cursor-locate.lua", "remember-floating.lua"} {
		if !strings.Contains(string(b), `dofile("`+dest+"/hypr/"+name+`")`) {
			t.Fatal(string(b))
		}
	}
}

func TestPortableKitty(t *testing.T) {
	home := t.TempDir()
	dir, err := kittyConfig(home)
	must(t, err)
	if dir != home+"/.config/quickintosh/kitty" {
		t.Fatal(dir)
	}
	path := dir + "/kitty.conf"
	must(t, os.WriteFile(path, []byte("keep"), 0600))
	_, err = kittyConfig(home)
	must(t, err)
	b, err := os.ReadFile(path)
	must(t, err)
	if string(b) != "keep" {
		t.Fatal(string(b))
	}
	other := home + "/.config/kitty"
	must(t, os.Rename(dir, other))
	must(t, os.Symlink(other, dir))
	if _, err = kittyConfig(home); err == nil {
		t.Fatal("redirected terminal profile")
	}
}
