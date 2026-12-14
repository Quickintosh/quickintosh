package main

import (
	"os"
	"testing"
)

func TestDRMOrder(t *testing.T) {
	root := t.TempDir()
	sys, dev := root+"/sys", root+"/dev"
	must(t, os.Mkdir(dev, 0755))
	for _, name := range []string{"card0", "card1", "card2"} {
		must(t, os.MkdirAll(sys+"/"+name+"/device", 0755))
		must(t, os.WriteFile(dev+"/"+name, nil, 0600))
		must(t, os.MkdirAll(sys+"/"+name+"-DP-1", 0755))
		must(t, os.WriteFile(sys+"/"+name+"-DP-1/status", []byte("disconnected\n"), 0600))
	}
	must(t, os.WriteFile(sys+"/card1/device/boot_vga", []byte("1\n"), 0600))
	if got := drmOrder(sys, dev); got != "" {
		t.Fatal(got)
	}
	for _, name := range []string{"card2", "card0"} {
		must(t, os.WriteFile(sys+"/"+name+"-DP-1/status", []byte("connected\n"), 0600))
	}
	if got := drmOrder(sys, dev); got != dev+"/card0:"+dev+"/card2:"+dev+"/card1" {
		t.Fatal(got)
	}
}
