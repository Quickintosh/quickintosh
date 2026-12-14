package main

import (
	"os"
	"path/filepath"
	"slices"
	"strconv"
	"strings"
)

// Prefer the GPU driving a connected panel and keep secondary outputs available.
// Leave device discovery to Aquamarine if sysfs does not identify a KMS output.
func drmOrder(sys, dev string) string {
	type card struct {
		node string
		rank int
	}
	var cards []card
	entries, _ := os.ReadDir(sys)
	read := func(p string) string { b, _ := os.ReadFile(p); return strings.TrimSpace(string(b)) }
	active := false
	for _, d := range entries {
		suffix, ok := strings.CutPrefix(d.Name(), "card")
		if !ok {
			continue
		}
		if _, e := strconv.ParseUint(suffix, 10, 32); e != nil {
			continue
		}
		node := filepath.Join(dev, d.Name())
		if _, e := os.Stat(node); e != nil {
			continue
		}
		outputs, _ := filepath.Glob(filepath.Join(sys, d.Name()+"-*", "status"))
		if len(outputs) == 0 {
			continue
		}
		rank := 0
		if read(filepath.Join(sys, d.Name(), "device", "boot_vga")) == "1" {
			rank++
		}
		for _, p := range outputs {
			if read(p) == "connected" {
				active = true
				rank += 2
				break
			}
		}
		cards = append(cards, card{node, rank})
	}
	if !active {
		return ""
	}
	slices.SortStableFunc(cards, func(a, b card) int { return b.rank - a.rank })
	var nodes []string
	for _, c := range cards {
		nodes = append(nodes, c.node)
	}
	return strings.Join(nodes, ":")
}
