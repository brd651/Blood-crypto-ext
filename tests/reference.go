// Public fixture producer. This program is never linked into the Blood package.
package main

import (
	"crypto/aes"
	"crypto/cipher"
	"crypto/ed25519"
	"crypto/hkdf"
	"crypto/hmac"
	"crypto/sha256"
	"crypto/sha512"
	"encoding/hex"
	"encoding/json"
	"hash"
	"os"
)

func main() {
	answers := map[string]string{}
	record := func(name string, value []byte) { answers[name] = hex.EncodeToString(value) }
	msg := []byte("public message")
	key := make([]byte, 32)
	for i := range key {
		key[i] = 7
	}
	for name, constructor := range map[string]func() hash.Hash{
		"256": sha256.New, "384": sha512.New384, "512": sha512.New,
	} {
		d := constructor()
		d.Write(msg)
		record("sha"+name, d.Sum(nil))
		mac := hmac.New(constructor, key)
		mac.Write(msg)
		record("mac"+name, mac.Sum(nil))
		prk, err := hkdf.Extract(constructor, key, msg)
		if err != nil {
			panic(err)
		}
		record("extract"+name, prk)
		okm, err := hkdf.Key(constructor, key, msg, "context", 73)
		if err != nil {
			panic(err)
		}
		record("derive"+name, okm)
	}
	for _, n := range []int{16, 32} {
		block, err := aes.NewCipher(key[:n])
		if err != nil {
			panic(err)
		}
		gcm, err := cipher.NewGCM(block)
		if err != nil {
			panic(err)
		}
		nonce := make([]byte, 12)
		for i := range nonce {
			nonce[i] = 2
		}
		name := "aes128"
		if n == 32 {
			name = "aes256"
		}
		record(name, gcm.Seal(nil, nonce, msg, []byte("fixture")))
	}
	seed := make([]byte, 32)
	for i := range seed {
		seed[i] = 3
	}
	sk := ed25519.NewKeyFromSeed(seed)
	record("public", sk.Public().(ed25519.PublicKey))
	record("signature", ed25519.Sign(sk, msg))
	if err := json.NewEncoder(os.Stdout).Encode(answers); err != nil {
		panic(err)
	}
}
