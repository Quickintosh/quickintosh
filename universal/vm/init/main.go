// PID 1 for the headless loader test. No host filesystem or network device.
package main

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"syscall"
)

func main() {
	if os.Getpid() != 1 {
		panic("guest init only")
	}
	defer syscall.Reboot(syscall.LINUX_REBOOT_CMD_POWER_OFF)
	if _, err := os.Stat("/nix/store"); !os.IsNotExist(err) {
		panic("unexpected store")
	}
	for _, fs := range []string{"devtmpfs", "proc", "sysfs"} {
		dest := map[string]string{"devtmpfs": "/dev", "proc": "/proc", "sysfs": "/sys"}[fs]
		if err := syscall.Mount(fs, dest, fs, 0, ""); err != nil {
			panic(err)
		}
	}
	for _, name := range []string{"Hyprland", "qs"} {
		paths, _ := filepath.Glob("/opt/qi-rt/*/bin/" + name)
		if len(paths) != 1 {
			panic(paths)
		}
		cmd := exec.Command(paths[0], "--version")
		cmd.Env = []string{"HOME=/tmp", "XDG_RUNTIME_DIR=/tmp", "QT_QPA_PLATFORM=offscreen"}
		cmd.Stdout = os.Stdout
		cmd.Stderr = os.Stderr
		if err := cmd.Run(); err != nil {
			fmt.Println(err)
			return
		}
	}
	fmt.Println("QI_LOADER_OK")
}
