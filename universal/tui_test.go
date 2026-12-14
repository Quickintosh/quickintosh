package main

import (
	tea "github.com/charmbracelet/bubbletea"
	"strings"
	"testing"
	"time"
)

func TestMenu(t *testing.T) {
	t.Setenv("NO_COLOR", "1")
	m := menu{}
	next, _ := m.Update(tea.KeyMsg{Type: tea.KeyDown})
	next, _ = next.Update(tea.KeyMsg{Type: tea.KeyEnter})
	if !strings.Contains(next.View(), "Recommended install") {
		t.Fatal("language selection failed")
	}
	m = next.(menu)
	m.stage = 2
	m.started = time.Now()
	for _, msg := range []tea.Msg{event{name: "@phase", bytes: 3}, event{bytes: 1000}, event{name: "@cached:item", bytes: 250}, event{name: "other", bytes: 250}, tea.KeyMsg{Type: tea.KeyRunes, Runes: []rune("l")}} {
		next, _ = m.Update(msg)
		m = next.(menu)
	}
	if !strings.Contains(m.View(), "50%") || !strings.Contains(m.View(), "other") || strings.Contains(m.View(), "\x1b[") || m.transferred != 250 {
		t.Fatal(m.View())
	}
}

func TestExtractionResetsDownloadCounters(t *testing.T) {
	m := menu{stage: 2, lang: 1, logs: true, total: 100, received: 100, transferred: 50}
	for _, msg := range []event{{name: "@phase", bytes: 4}, {name: "@extract-total", bytes: 500}, {name: "@unpacked:desktop", bytes: 150}} {
		next, _ := m.Update(msg)
		m = next.(menu)
	}
	if !strings.Contains(m.View(), "30%") || !strings.Contains(m.View(), "desktop") || m.transferred != 150 {
		t.Fatal(m.View())
	}
}
