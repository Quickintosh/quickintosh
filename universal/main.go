package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"reflect"
	"runtime"
	"slices"
	"strings"
	"syscall"
)

const helper = "/opt/quickintosh/bin/quickintosh-update"
const start = "/usr/local/bin/start-quickintosh"
const desktop = "/usr/share/wayland-sessions/quickintosh.desktop"
const entry = "[Desktop Entry]\nName=Quickintosh\nType=Application\nExec=/usr/local/bin/start-quickintosh\nDesktopNames=Quickintosh;Hyprland;\n"

func distro() string {
	data, err := os.ReadFile("/etc/os-release")
	if os.IsNotExist(err) {
		data, err = os.ReadFile("/usr/lib/os-release")
	}
	if err != nil {
		return "unknown"
	}
	return detectDistro(string(data))
}

// Never source os-release as root. Use complete tokens and prefer the actual
// distribution ID over ID_LIKE (e.g. CachyOS and EndeavourOS).
func detectDistro(data string) string {
	id, like := "", ""
	for line := range strings.SplitSeq(data, "\n") {
		key, value, ok := strings.Cut(strings.TrimSpace(line), "=")
		if !ok {
			continue
		}
		value = strings.Trim(strings.TrimSpace(value), "\"'")
		switch key {
		case "ID":
			id = value
		case "ID_LIKE":
			like = value
		}
	}
	if id == "" {
		return "unknown"
	}
	if packages(id) == nil && slices.Contains(strings.Fields(like), "arch") {
		return "arch"
	}
	return id
}

func graphics() string {
	paths, _ := filepath.Glob("/sys/class/drm/card[0-9]*/device/vendor")
	var names []string
	for _, p := range paths {
		b, _ := os.ReadFile(p)
		id := strings.TrimSpace(string(b))
		name := map[string]string{"0x1002": "AMD", "0x8086": "Intel", "0x10de": "NVIDIA (experimental)", "0x1af4": "Virtio"}[id]
		if name == "" {
			name = id
		}
		names = append(names, name)
	}
	if len(names) == 0 {
		return "unknown"
	}
	return strings.Join(names, " + ")
}
func packages(id string) []string {
	switch id {
	case "arch", "endeavouros", "cachyos":
		return strings.Fields("pacman -S --needed --noconfirm polkit python dbus pipewire wireplumber xdg-desktop-portal xdg-desktop-portal-gtk gvfs mesa")
	case "debian", "ubuntu", "linuxmint":
		return strings.Fields("apt-get install -y --no-remove pkexec python3 dbus-user-session pipewire wireplumber xdg-desktop-portal libgl1-mesa-dri")
	case "fedora":
		return strings.Fields("dnf install -y polkit python3 dbus-daemon pipewire wireplumber xdg-desktop-portal mesa-dri-drivers")
	case "nixos":
		return []string{}
	}
	return nil
}

// A system service can have neither HOME nor XDG_CACHE_HOME. Give that
// invocation its own temporary directory and leave other users' caches alone.
func checkCache() (string, func(), error) {
	base, err := os.UserCacheDir()
	if err != nil || !filepath.IsAbs(base) {
		dir, err := os.MkdirTemp("", "quickintosh-check-")
		if err != nil {
			return "", nil, err
		}
		return dir, func() { os.RemoveAll(dir) }, nil
	}
	dir := filepath.Join(base, "quickintosh")
	return dir, func() {}, os.MkdirAll(dir, 0700)
}
func status(ctx context.Context, remote bool) error {
	m, err := system.read("current")
	if err != nil {
		return err
	}
	out := map[string]any{"installed": m.Version, "available": false, "size": 0}
	if login := os.Getenv("QUICKINTOSH_LOGIN_VERSION"); versionRE.MatchString(login) && login != m.Version {
		before, e := system.read("releases/" + login)
		out["loginRequired"] = e != nil || !reflect.DeepEqual(compositorSet(before), compositorSet(m))
	}
	_, err = system.read("previous")
	out["rollback"] = err == nil
	if remote {
		cache, cleanup, err := checkCache()
		if err != nil {
			return err
		}
		defer cleanup()
		next, _, err := fetch(ctx, cache+"/manifest.json")
		if err != nil {
			return err
		}
		if next.Sequence > m.Sequence {
			existing := map[string]string{}
			for _, c := range m.Components {
				existing[c.Name] = c.Tree
			}
			var size int64
			for _, c := range next.Components {
				if existing[c.Name] != c.Tree {
					size += c.Size
				}
			}
			out["version"] = next.Version
			out["available"] = true
			out["notes"] = next.Notes
			out["size"] = size
		}
	}
	return json.NewEncoder(os.Stdout).Encode(out)
}

const pamPath = "/etc/pam.d/quickintosh-lock"

// Older Arch setups own a separate include stack. Leave that stack and its
// public service in place for both launchers, including after portable removal.
func sharedArchPolicy(id, path string) bool {
	if id != "arch" && id != "cachyos" && id != "endeavouros" {
		return false
	}
	const expected = "# Quickintosh Arch host policy\nauth include quickintosh-system-auth\n"
	for _, file := range []string{path, filepath.Join(filepath.Dir(path), "quickintosh-system-auth")} {
		st, err := os.Lstat(file)
		if err != nil || !st.Mode().IsRegular() || st.Size() == 0 || st.Mode().Perm()&0022 != 0 || st.Sys().(*syscall.Stat_t).Uid != uint32(os.Geteuid()) {
			return false
		}
	}
	value, err := os.ReadFile(path)
	return err == nil && string(value) == expected
}

func pamPolicy(id string) string {
	stack := "system-auth"
	switch id {
	case "ubuntu", "debian", "linuxmint":
		stack = "common-auth"
	case "fedora":
		stack = "password-auth"
	}
	return "# Quickintosh portable session\nauth include " + stack + "\n"
}
func register(id string) error {
	b, err := os.ReadFile("/proc/self/exe")
	if err != nil {
		return err
	}
	if err = atomic(helper, b, 0755); err != nil {
		return err
	}
	sessions, e := os.OpenFile(system.state+"/sessions", os.O_CREATE|os.O_RDONLY, 0644)
	if e != nil {
		return e
	}
	sessions.Close()
	if id == "nixos" {
		return nil
	}
	if !sharedArchPolicy(id, pamPath) {
		if err = atomic(pamPath, []byte(pamPolicy(id)), 0644); err != nil {
			return err
		}
	}
	for _, p := range []string{start, desktop} {
		if err = os.MkdirAll(filepath.Dir(p), 0755); err != nil {
			return err
		}
	}
	if err = link(helper, start); err != nil {
		return err
	}
	return atomic(desktop, []byte(entry), 0644)
}
func preflight(id string) error {
	if runtime.GOARCH != "amd64" || packages(id) == nil {
		return errors.New("unsupported platform")
	}
	if _, err := os.Stat("/run/systemd/system"); err != nil {
		return err
	}
	for p, want := range map[string]string{"/opt/qi-rt": system.base + "/runtime", start: helper, desktop: entry, pamPath: pamPolicy(id)} {
		if (id == "nixos" && p != "/opt/qi-rt") || (p == pamPath && sharedArchPolicy(id, p)) {
			continue
		}
		if _, err := os.Lstat(p); os.IsNotExist(err) {
			continue
		}
		got, err := os.Readlink(p)
		if p == desktop || p == pamPath {
			var b []byte
			b, err = os.ReadFile(p)
			got = string(b)
		}
		if err != nil || got != want {
			return errors.New("existing installation conflicts at " + p)
		}
	}
	return nil
}
func claim(dir string, create bool) error {
	marker := dir + "/.quickintosh-portable"
	if create {
		if err := os.MkdirAll(filepath.Dir(dir), 0755); err != nil {
			return err
		}
		if err := os.Mkdir(dir, 0755); err == nil {
			return atomic(marker, []byte("1\n"), 0644)
		} else if !os.IsExist(err) {
			return err
		}
	}
	st, err := os.Lstat(dir)
	if err != nil {
		return err
	}
	b, err := os.ReadFile(marker)
	if !st.IsDir() || st.Mode().Perm()&0022 != 0 || st.Sys().(*syscall.Stat_t).Uid != 0 || err != nil || string(b) != "1\n" {
		return errors.New("unmanaged directory: " + dir)
	}
	return nil
}
func run(ctx context.Context, action string, custom bool, report progress) error {
	id := distro()
	if action == "diagnose" {
		fmt.Println(id, runtime.GOARCH, graphics())
		if err := preflight(id); err != nil {
			return err
		}
		m, err := system.read("current")
		if err != nil {
			return err
		}
		return system.check(m)
	}
	if action == "status" || action == "check" {
		return status(ctx, action == "check")
	}
	if action == "download" {
		return prefetch(ctx)
	}
	if action == "apply" {
		return apply(ctx, "")
	}
	if action == "session" {
		return session()
	}
	if action == "ready" {
		return ready()
	}
	var probe func(context.Context, string) error
	if action == "update-live" || action == "rollback-live" {
		var stop context.CancelFunc
		ctx, stop, probe = liveControl(ctx, os.Stdin, os.Stdout)
		defer stop()
		action = strings.TrimSuffix(action, "-live")
	}
	if !slices.Contains([]string{"install", "update", "repair", "rollback", "uninstall"}, action) {
		return errors.New("expected install, diagnose, status, check, update, repair, rollback or uninstall")
	}
	if os.Geteuid() != 0 {
		return errors.New("administrative authorization required")
	}
	syscall.Umask(0022)
	os.Setenv("PATH", "/usr/sbin:/usr/bin:/sbin:/bin:/run/current-system/sw/bin")
	if err := preflight(id); err != nil {
		return err
	}
	for _, dir := range []string{system.base, system.state} {
		if err := claim(dir, action == "install"); err != nil {
			return err
		}
	}
	lock, err := system.lock()
	if err != nil {
		return err
	}
	defer lock.Close()
	if action == "update" {
		if _, err = system.read("current"); err != nil {
			return err
		}
	}
	switch action {
	case "rollback":
		return system.rollbackChecked(ctx, probe)
	case "uninstall":
		sessions, err := os.Open(system.state + "/sessions")
		if err != nil && !os.IsNotExist(err) {
			return err
		}
		if sessions != nil {
			defer sessions.Close()
			if syscall.Flock(int(sessions.Fd()), syscall.LOCK_EX|syscall.LOCK_NB) != nil {
				return errors.New("log out of all Quickintosh sessions before uninstalling")
			}
		}
		if id != "nixos" {
			for _, p := range []string{desktop, start, pamPath} {
				if p == pamPath && sharedArchPolicy(id, p) {
					continue
				}
				if err = os.Remove(p); err != nil && !os.IsNotExist(err) {
					return err
				}
			}
		}
		if err = os.Remove("/opt/qi-rt"); err != nil && !os.IsNotExist(err) {
			return err
		}
		if err = os.RemoveAll(system.base); err != nil {
			return err
		}
		return os.RemoveAll(system.state)
	}
	report("@phase", 1)
	var data []byte
	if action == "repair" {
		data, err = system.repairIndex()
	} else {
		_, data, err = fetch(ctx, system.state+"/manifests/latest")
	}
	if err != nil {
		return err
	}
	report("@phase", 2)
	if action == "install" && !custom {
		if args := packages(id); len(args) > 0 {
			if args[0] == "apt-get" {
				refresh := exec.CommandContext(ctx, "apt-get", "update", "--error-on=any")
				refresh.Stdout = os.Stderr
				refresh.Stderr = os.Stderr
				if err = refresh.Run(); err != nil {
					return fmt.Errorf("refresh package indexes: %w", err)
				}
			}
			cmd := exec.CommandContext(ctx, args[0], args[1:]...)
			cmd.Stdout = os.Stderr
			cmd.Stderr = os.Stderr
			if err = cmd.Run(); err != nil {
				return err
			}
		}
	}
	if err = link(system.base+"/runtime", "/opt/qi-rt"); err != nil {
		return err
	}
	if err = system.installChecked(ctx, data, report, probe); err != nil {
		return err
	}
	if action == "install" || action == "repair" {
		report("@phase", 6)
		return register(id)
	}
	return nil
}
func main() {
	args := os.Args[1:]
	action := "install"
	if len(args) > 0 && !strings.HasPrefix(args[0], "-") {
		action = args[0]
		args = args[1:]
	}
	if filepath.Base(os.Args[0]) == "start-quickintosh" {
		action = "session"
	}
	if localVersion != "" {
		if err := configureMedia(); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		if (action == "inspect" || action == "verify-kit") && len(args) == 0 {
			if err := inspectMedia(context.Background(), action == "verify-kit", os.Stdout); err != nil {
				fmt.Fprintln(os.Stderr, err)
				os.Exit(1)
			}
			return
		}
	}
	if action == "try-session" && len(args) == 1 && versionRE.MatchString(args[0]) {
		ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
		defer stop()
		if err := apply(ctx, args[0]); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}
	if action == "verify" && len(args) == 1 {
		data, e := os.ReadFile(args[0])
		if e == nil {
			var m manifest
			m, e = verify(data)
			if e == nil {
				fmt.Println(m.Version)
				return
			}
		}
		fmt.Fprintln(os.Stderr, e)
		os.Exit(1)
	}
	for _, a := range args {
		if a != "--yes" && a != "--skip-packages" && a != "--no-color" {
			fmt.Fprintln(os.Stderr, "unknown option", a)
			os.Exit(2)
		}
	}
	if slices.Contains(args, "--no-color") {
		os.Setenv("NO_COLOR", "1")
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	var err error
	if action == "install" && !slices.Contains(args, "--yes") {
		err = interactive(ctx, stop)
	} else {
		err = run(ctx, action, slices.Contains(args, "--skip-packages"), func(name string, n int64) {
			if name == "@phase" {
				return
			}
			if name == "@verify-total" || name == "@verified" {
				fmt.Println(name, n)
				return
			}
			if name == "@extract-total" {
				fmt.Println("@extract", n)
				return
			}
			if item, ok := strings.CutPrefix(name, "@unpacked:"); ok {
				fmt.Println("@unpacked", n, item)
				return
			}
			fmt.Println(n, strings.TrimPrefix(name, "@cached:"))
		})
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
