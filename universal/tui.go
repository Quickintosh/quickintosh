package main

import (
	"context"
	"errors"
	"fmt"
	tea "github.com/charmbracelet/bubbletea"
	"github.com/charmbracelet/lipgloss"
	"os"
	"strings"
	"time"
)

type event struct {
	name  string
	bytes int64
	done  bool
	err   error
}
type menu struct {
	ctx                              context.Context
	cancel                           context.CancelFunc
	events                           chan event
	stage, lang, index, frame, phase int
	logs                             bool
	lines                            []string
	total, received, transferred     int64
	started                          time.Time
	err                              error
}

var words = [3][6]string{
	{"Instalação recomendada", "Personalizada (dependências já instaladas)", "Instalando", "Ver logs", "Confirmar", "Concluído"},
	{"Recommended install", "Custom (dependencies already installed)", "Installing", "Show logs", "Confirm", "Complete"},
	{"Instalación recomendada", "Personalizada (dependencias ya instaladas)", "Instalando", "Ver registros", "Confirmar", "Listo"},
}

var steps = [3][7]string{
	{"Sistema e GPU", "Manifesto assinado", "Dependências do sistema", "Download", "Verificação e extração", "Ativação", "Registro da sessão"},
	{"System and GPU", "Signed manifest", "System dependencies", "Download", "Verification and extraction", "Activation", "Session registration"},
	{"Sistema y GPU", "Manifiesto firmado", "Dependencias del sistema", "Descarga", "Verificación y extracción", "Activación", "Registro de sesión"},
}

func (m menu) Init() tea.Cmd   { return nil }
func (m menu) listen() tea.Msg { return <-m.events }

type tick time.Time

func pulse() tea.Cmd {
	return tea.Tick(120*time.Millisecond, func(t time.Time) tea.Msg { return tick(t) })
}
func (m menu) Update(msg tea.Msg) (tea.Model, tea.Cmd) {
	switch v := msg.(type) {
	case tick:
		m.frame++
		return m, pulse()
	case event:
		if v.done {
			m.err = v.err
			m.stage = 3
			return m, tea.Quit
		}
		if v.name == "@phase" {
			m.phase = int(v.bytes)
		} else if v.name == "" || v.name == "@extract-total" {
			m.received, m.transferred = 0, 0
			m.started = time.Now()
			m.total = v.bytes
		} else {
			if item, ok := strings.CutPrefix(v.name, "@unpacked:"); ok {
				v.name = item
				m.transferred += v.bytes
			} else if strings.HasPrefix(v.name, "@cached:") {
				v.name = strings.TrimPrefix(v.name, "@cached:")
			} else {
				m.transferred += v.bytes
			}
			m.received += v.bytes
			if len(m.lines) == 0 || m.lines[len(m.lines)-1] != v.name {
				m.lines = append(m.lines, v.name)
			}
		}
		return m, m.listen
	case tea.KeyMsg:
		if v.String() == "ctrl+c" || v.String() == "esc" {
			m.cancel()
			if m.stage < 2 {
				m.err = context.Canceled
				return m, tea.Quit
			}
			return m, nil
		}
		if m.stage == 2 {
			if v.String() == "l" {
				m.logs = !m.logs
			}
			return m, nil
		}
		count := 3 - m.stage
		switch v.String() {
		case "up", "k":
			m.index = (m.index + count - 1) % count
		case "down", "j":
			m.index = (m.index + 1) % count
		case "enter":
			if m.stage == 0 {
				m.lang = m.index
				m.index = 0
				m.stage = 1
				return m, nil
			}
			m.stage = 2
			m.started = time.Now()
			return m, tea.Batch(m.listen, pulse(), func() tea.Msg {
				err := run(m.ctx, "install", m.index == 1, func(name string, n int64) { m.events <- event{name: name, bytes: n} })
				m.events <- event{done: true, err: err}
				return nil
			})
		}
	}
	return m, nil
}
func (m menu) View() string {
	title := "Quickintosh"
	if os.Getenv("NO_COLOR") == "" {
		title = lipgloss.NewStyle().Bold(true).Foreground(lipgloss.Color("#62B5FF")).Render(title)
	}
	out := "\n    " + title + "\n    The BEST Linux desktop inspired by macOS.\n\n"
	t := words[m.lang]
	if m.stage == 3 {
		if m.err != nil {
			return ""
		}
		return out + "    ✓ " + t[5] + "\n"
	}
	if m.stage < 2 {
		options := []string{"Português", "English", "Español"}
		if m.stage == 1 {
			out += "    " + distro() + " · " + graphics() + "\n"
			options = t[:2]
		} else {
			out += "    ◆ Language\n"
		}
		for i, line := range options {
			prefix := "      "
			if i == m.index {
				prefix = "    › "
			}
			out += prefix + line + "\n"
		}
		return out + "\n    ↑ ↓    ↵ " + t[4] + "\n"
	}
	rate := float64(m.transferred) / time.Since(m.started).Seconds()
	out += fmt.Sprintf("    %c %s\n", []rune("◐◓◑◒")[m.frame%4], t[2])
	for i, label := range steps[m.lang] {
		symbol := "○"
		if i < m.phase {
			symbol = "✓"
		} else if i == m.phase {
			symbol = "◉"
		}
		if i == 2 && m.index == 1 {
			symbol = "–"
		}
		if i == 0 {
			label += "   " + distro() + " · " + graphics()
		}
		out += fmt.Sprintf("    %s %s\n", symbol, label)
	}
	if m.total > 0 && (m.phase == 3 || m.phase == 4) {
		n := min(30, int(m.received*30/m.total))
		out += fmt.Sprintf("    %s%s %d%%\n    %.1f MB/s  ETA %.0fs\n", strings.Repeat("█", n), strings.Repeat("░", 30-n), 100*m.received/m.total, rate/1e6, float64(m.total-m.received)/max(1, rate))
	}
	if m.logs {
		for _, line := range m.lines[max(0, len(m.lines)-6):] {
			out += "    " + line + "\n"
		}
	}
	return out + "\n    L " + t[3] + "   Ctrl+C\n"
}
func interactive(ctx context.Context, cancel context.CancelFunc) error {
	if os.Geteuid() != 0 {
		return errors.New("run the installer via pkexec or sudo")
	}
	result, err := tea.NewProgram(menu{ctx: ctx, cancel: cancel, events: make(chan event, 32)}, tea.WithInputTTY(), tea.WithoutSignalHandler()).Run()
	if err != nil {
		return err
	}
	return result.(menu).err
}
