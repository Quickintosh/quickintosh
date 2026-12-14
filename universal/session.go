package main

import (
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strings"
	"syscall"
)

func kittyConfig(home string) (string, error) {
	dir := filepath.Join(home, ".config/quickintosh/kitty")
	if err := os.MkdirAll(dir, 0700); err != nil {
		return "", err
	}
	real, err := filepath.EvalSymlinks(dir)
	if err != nil || real != dir {
		return "", errors.New("refusing redirected Quickintosh terminal directory")
	}
	f, err := os.OpenFile(dir+"/kitty.conf", os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if errors.Is(err, os.ErrExist) {
		return dir, nil
	}
	if err != nil {
		return "", err
	}
	_, err = f.WriteString("include colors.conf\n")
	return dir, errors.Join(err, f.Close())
}

func session() error {
	if os.Geteuid() == 0 || os.Getenv("WAYLAND_DISPLAY") != "" || os.Getenv("DISPLAY") != "" {
		return errors.New("start from a user TTY or login manager")
	}
	run := os.Getenv("XDG_RUNTIME_DIR")
	if !filepath.IsAbs(run) {
		return errors.New("missing login runtime directory")
	}
	lock, err := os.OpenFile(run+"/quickintosh.lock", os.O_CREATE|os.O_RDWR, 0600)
	if err != nil {
		return err
	}
	defer lock.Close()
	if syscall.Flock(int(lock.Fd()), syscall.LOCK_EX|syscall.LOCK_NB) != nil {
		return errors.New("Quickintosh is already running")
	}
	sessions, err := os.Open(system.state + "/sessions")
	if err != nil {
		return err
	}
	defer sessions.Close()
	if err = syscall.Flock(int(sessions.Fd()), syscall.LOCK_SH|syscall.LOCK_NB); err != nil {
		return errors.New("uninstallation in progress")
	}
	m, err := system.read("current")
	if err == nil {
		err = system.check(m)
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, err, "trying previous release")
		m, err = system.read("previous")
		if err != nil {
			return err
		}
		if err = system.check(m); err != nil {
			return err
		}
	}
	home, err := os.UserHomeDir()
	if err != nil {
		return err
	}
	kitty, err := kittyConfig(home)
	if err != nil {
		return err
	}
	dir := run + "/quickintosh-" + m.Version
	state := home + "/.local/state/quickintosh/rice"
	for _, p := range []string{dir + "/hypr", dir + "/scripts", state, home + "/.config/quickintosh", home + "/.local/share/quickintosh", home + "/.cache/quickintosh"} {
		if err = os.MkdirAll(p, 0700); err != nil {
			return err
		}
	}
	root := "/opt/qi-rt/" + m.Bundle
	if err = link(root, desktopPath()); err != nil {
		return err
	}
	bin := desktopPath() + "/runtime/bin"
	if err = renderConfig(root, dir, dir, home, bin); err != nil {
		return err
	}
	if err = atomic(state+"/active-shell", []byte("quickintosh\n"), 0600); err != nil {
		return err
	}
	for _, key := range []string{"QT_PLUGIN_PATH", "QML_IMPORT_PATH", "QML2_IMPORT_PATH", "QT_QPA_PLATFORMTHEME"} {
		os.Unsetenv(key)
	}
	data := os.Getenv("XDG_DATA_DIRS")
	if data == "" {
		data = "/usr/local/share:/usr/share"
	}
	for k, v := range map[string]string{
		"KITTY_CONFIG_DIRECTORY": kitty,
		"QUICKINTOSH_PORTABLE":   "1", "QUICKINTOSH_COMPOSITOR_BUNDLE": root, "QUICKINTOSH_LOGIN_VERSION": m.Version, "QUICKINTOSH_SESSION": "1", "QUICKINTOSH_BIN": bin, "QUICKINTOSH_CLI": bin + "/quickintosh",
		"QUICKINTOSH_ORIGINAL_LD_LIBRARY_PATH": os.Getenv("LD_LIBRARY_PATH"), "RICE_SHELL_STATE_DIR": state,
		"RICE_SHELL_MANIFEST": desktopPath() + "/config/shells.json", "RICE_CATALOG": desktopPath() + "/config/rices.json",
		"PATH": bin + ":" + os.Getenv("PATH"), "XDG_DATA_DIRS": desktopPath() + "/runtime/share:" + data,
		"XDG_CURRENT_DESKTOP": "Quickintosh:Hyprland", "XDG_SESSION_TYPE": "wayland", "XDG_SESSION_DESKTOP": "quickintosh", "QT_QPA_PLATFORM": "wayland",
	} {
		os.Setenv(k, v)
	}
	if distro() != "nixos" {
		os.Setenv("QUICKINTOSH_PLATFORM", "arch")
	}
	args := []string{root + "/graphics/bin/nixGLIntel", root + "/runtime/bin/Hyprland", "--config", dir + "/hypr/hyprland.lua"}
	if os.Getenv("DBUS_SESSION_BUS_ADDRESS") == "" {
		args = append([]string{"dbus-run-session", "--"}, args...)
	}
	if os.Getenv("AQ_DRM_DEVICES") == "" {
		if nodes := drmOrder("/sys/class/drm", "/dev/dri"); nodes != "" {
			os.Setenv("AQ_DRM_DEVICES", nodes)
		}
	}
	cmd := exec.Command(args[0], args[1:]...)
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	return cmd.Run()
}
func ready() error {
	if os.Geteuid() == 0 || os.Getenv("QUICKINTOSH_PORTABLE") != "1" {
		return errors.New("outside session")
	}
	runtime := filepath.Dir(os.Getenv("QUICKINTOSH_BIN"))
	agent := exec.Command(runtime + "/libexec/polkit-gnome-authentication-agent-1")
	if err := agent.Start(); err != nil {
		return err
	}
	return exec.Command("dbus-update-activation-environment", "--systemd", "WAYLAND_DISPLAY", "XDG_CURRENT_DESKTOP", "XDG_SESSION_DESKTOP", "XDG_SESSION_TYPE").Run()
}

var hyprHome = regexp.MustCompile(`os\.getenv\("HOME"\)[ \t]*\.\.[ \t]*"/\.config/hypr/`)

func renderConfig(root, dir, stage, home, bin string) error {
	var err error
	rewrite := strings.NewReplacer("/home/demo/scripts/", dir+"/scripts/", "/home/pg/scripts/", dir+"/scripts/",
		"/home/demo/.config/hypr/", dir+"/hypr/", "/home/pg/.config/hypr/", dir+"/hypr/",
		"/home/demo/", home+"/", "/home/pg/", home+"/", "/run/current-system/sw/bin/", bin+"/",
		"os.getenv(\"HOME\") .. \"/.local/bin/rice-shell\"", "rice",
		"systemctl --user start nixos-fake-graphical-session.target", helper+" ready",
		"touch /tmp/borders-off-global", "touch "+dir+"/borders-off-global")
	for _, sub := range []string{"hypr", "scripts"} {
		err = filepath.WalkDir(root+"/"+sub, func(p string, d os.DirEntry, e error) error {
			if e != nil {
				return e
			}
			dest := stage + strings.TrimPrefix(p, root)
			if d.IsDir() {
				return os.MkdirAll(dest, 0700)
			}
			b, e := os.ReadFile(p)
			if e != nil {
				return e
			}
			text := hyprHome.ReplaceAllStringFunc(string(b), func(string) string { return `"` + dir + "/hypr/" })
			text = rewrite.Replace(text)
			text = strings.ReplaceAll(text, "/.local/state/nixos-rice/active-shell", "/.local/state/quickintosh/rice/active-shell")
			text = strings.ReplaceAll(text, `"XDG_CURRENT_DESKTOP", "Hyprland"`, `"XDG_CURRENT_DESKTOP", "Quickintosh:Hyprland"`)
			text = strings.ReplaceAll(text, `"XDG_SESSION_DESKTOP", "Hyprland"`, `"XDG_SESSION_DESKTOP", "quickintosh"`)
			text = strings.ReplaceAll(text, "XDG_CURRENT_DESKTOP=Hyprland XDG_SESSION_DESKTOP=Hyprland", "XDG_CURRENT_DESKTOP=Quickintosh:Hyprland XDG_SESSION_DESKTOP=quickintosh")
			if d.Name() == "hyprland.lua" {
				text = "hl.config({ecosystem={no_update_news=true}})\n" + text
				text = "hl.env(\"LD_LIBRARY_PATH\", os.getenv(\"QUICKINTOSH_ORIGINAL_LD_LIBRARY_PATH\") or \"\")\n" + text
			}
			return atomic(dest, []byte(text), 0700)
		})
		if err != nil {
			return err
		}
	}
	return nil
}
