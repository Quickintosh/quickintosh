// Disposable guest feed. The signing key exists only during fixture generation.
package main

import (
	"crypto/ed25519"
	"crypto/rand"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"strings"
)

func main() {
	if len(os.Args) > 1 && os.Args[1] == "sign" {
		pub, priv, err := ed25519.GenerateKey(rand.Reader)
		if err != nil {
			log.Fatal(err)
		}
		for _, path := range os.Args[2:] {
			b, err := os.ReadFile(path)
			if err != nil {
				log.Fatal(err)
			}
			signed, err := json.Marshal(struct{ Payload, Signature []byte }{b, ed25519.Sign(priv, b)})
			if err != nil {
				log.Fatal(err)
			}
			if err = os.WriteFile(path+".json", signed, 0644); err != nil {
				log.Fatal(err)
			}
		}
		fmt.Println(base64.StdEncoding.EncodeToString(pub))
		return
	}
	http.HandleFunc("/latest/download/manifest.json", func(w http.ResponseWriter, r *http.Request) {
		version, err := os.ReadFile("/run/qi-feed")
		if err != nil {
			http.Error(w, "offline", 503)
			return
		}
		v := strings.TrimSpace(string(version))
		if v != "1" && v != "2" {
			http.Error(w, "no release", 404)
			return
		}
		w.Header().Set("ETag", fmt.Sprintf("%q", v))
		http.ServeFile(w, r, filepath.Join("release", v+".json"))
	})
	http.HandleFunc("/download/{version}/{pack}", func(w http.ResponseWriter, r *http.Request) {
		file := r.PathValue("pack")
		if !filepath.IsLocal(file) || !strings.HasSuffix(file, ".pack") {
			http.NotFound(w, r)
			return
		}
		version := r.PathValue("version")
		if version != "2026.12.13.1" && version != "2026.12.13.2" {
			http.NotFound(w, r)
			return
		}
		path := filepath.Join("release", version, file)
		if _, err := os.Stat(path); os.IsNotExist(err) {
			path = filepath.Join("release", file)
		}
		log.Print(version, " ", file, " ", r.Header.Get("Range"))
		if file == "runtime-9902.pack" {
			mode, _ := os.ReadFile("/run/qi-fault")
			switch strings.TrimSpace(string(mode)) {
			case "offline":
				http.Error(w, "temporary outage", http.StatusServiceUnavailable)
				return
			case "truncate", "corrupt":
				data, err := os.ReadFile(path)
				if err != nil || len(data) < 64 || r.Header.Get("Range") != fmt.Sprintf("bytes=0-%d", len(data)-1) {
					http.Error(w, "unexpected probe", 400)
					return
				}
				w.Header().Set("Content-Range", fmt.Sprintf("bytes 0-%d/%d", len(data)-1, len(data)))
				w.Header().Set("Content-Length", fmt.Sprint(len(data)))
				w.WriteHeader(http.StatusPartialContent)
				if strings.TrimSpace(string(mode)) == "truncate" {
					w.Write(data[:32])
				} else {
					data[0] ^= 1
					w.Write(data)
				}
				return
			}
		}
		http.ServeFile(w, r, path)
	})
	log.Fatal(http.ListenAndServe("127.0.0.1:18714", nil))
}
