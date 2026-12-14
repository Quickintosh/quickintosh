// Offline signing tool. Accept the signing seed only via stdin.
package main

import (
	"crypto/ed25519"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"strings"
)

func main() {
	if len(os.Args) != 3 {
		panic("usage: sign payload.json public-key-base64 < seed-base64")
	}
	b, err := io.ReadAll(io.LimitReader(os.Stdin, 256))
	if err != nil {
		panic(err)
	}
	seed, err := base64.StdEncoding.DecodeString(strings.TrimSpace(string(b)))
	if err != nil || len(seed) != ed25519.SeedSize {
		panic("invalid signing seed")
	}
	key := ed25519.NewKeyFromSeed(seed)
	if base64.StdEncoding.EncodeToString(key.Public().(ed25519.PublicKey)) != os.Args[2] {
		panic("pinned public key mismatch")
	}
	payload, err := os.ReadFile(os.Args[1])
	if err != nil {
		panic(err)
	}
	if !json.Valid(payload) {
		panic("invalid manifest")
	}
	data, err := json.Marshal(struct{ Payload, Signature []byte }{payload, ed25519.Sign(key, payload)})
	if err != nil {
		panic(err)
	}
	fmt.Println(string(data))
}
