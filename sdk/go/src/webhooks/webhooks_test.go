package webhooks_test

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"strconv"
	"testing"
	"time"

	"github.com/madelinecameron/constellation/sdk/go/src/webhooks"
)

func sign(secret, body []byte) string {
	h := hmac.New(sha256.New, secret)
	h.Write(body)
	return hex.EncodeToString(h.Sum(nil))
}

func TestComputeHMAC(t *testing.T) {
	got := webhooks.ComputeHMAC([]byte("k"), []byte("hello"), webhooks.SHA256)
	want := sign([]byte("k"), []byte("hello"))
	if got != want {
		t.Fatalf("got %s want %s", got, want)
	}
}

func TestVerifyHMACMatch(t *testing.T) {
	body := []byte("body")
	sig := webhooks.ComputeHMAC([]byte("k"), body, webhooks.SHA256)
	if !webhooks.VerifyHMAC([]byte("k"), body, sig, "", webhooks.SHA256) {
		t.Fatal("expected match")
	}
}

func TestVerifyHMACMismatch(t *testing.T) {
	if webhooks.VerifyHMAC([]byte("k"), []byte("x"), "deadbeef", "", webhooks.SHA256) {
		t.Fatal("expected mismatch")
	}
}

func TestVerifyHMACWithPrefix(t *testing.T) {
	body := []byte("body")
	sig := "sha256=" + webhooks.ComputeHMAC([]byte("k"), body, webhooks.SHA256)
	if !webhooks.VerifyHMAC([]byte("k"), body, sig, "sha256=", webhooks.SHA256) {
		t.Fatal("expected match")
	}
}

func TestVerifyGitHub(t *testing.T) {
	body := []byte(`{"action":"opened"}`)
	sig := "sha256=" + sign([]byte("secret"), body)
	if !webhooks.VerifyGitHub([]byte("secret"), body, sig) {
		t.Fatal("expected match")
	}
}

func TestVerifyGitHubBareHexRejected(t *testing.T) {
	body := []byte("x")
	bare := sign([]byte("secret"), body)
	if webhooks.VerifyGitHub([]byte("secret"), body, bare) {
		t.Fatal("expected reject without sha256= prefix")
	}
}

func TestVerifyGitHubMismatch(t *testing.T) {
	if webhooks.VerifyGitHub([]byte("secret"), []byte("x"), "sha256=abc") {
		t.Fatal("expected mismatch")
	}
}

func TestVerifyStripe(t *testing.T) {
	ts := time.Now().Unix()
	body := []byte(`{"id":"evt_1"}`)
	sig := webhooks.ComputeHMAC([]byte("whsec"), []byte(fmt.Sprintf("%d.%s", ts, body)), webhooks.SHA256)
	header := fmt.Sprintf("t=%d,v1=%s", ts, sig)
	if !webhooks.VerifyStripe([]byte("whsec"), body, header, 5*time.Minute) {
		t.Fatal("expected match")
	}
}

func TestVerifyStripeOldTimestampRejected(t *testing.T) {
	ts := time.Now().Unix() - 1000
	header := fmt.Sprintf("t=%d,v1=deadbeef", ts)
	if webhooks.VerifyStripe([]byte("whsec"), []byte("{}"), header, 5*time.Minute) {
		t.Fatal("expected reject for old timestamp")
	}
}

func TestVerifyStripeBadSignature(t *testing.T) {
	ts := time.Now().Unix()
	header := fmt.Sprintf("t=%d,v1=deadbeef", ts)
	if webhooks.VerifyStripe([]byte("whsec"), []byte("{}"), header, 0) {
		t.Fatal("expected reject")
	}
}

func TestVerifyStripeMissingT(t *testing.T) {
	if webhooks.VerifyStripe([]byte("whsec"), []byte("{}"), "v1=abc", 0) {
		t.Fatal("expected reject")
	}
}

func TestVerifyStripeEmptyHeader(t *testing.T) {
	if webhooks.VerifyStripe([]byte("whsec"), []byte("{}"), "", 0) {
		t.Fatal("expected reject")
	}
}

func TestVerifySlack(t *testing.T) {
	ts := strconv.FormatInt(time.Now().Unix(), 10)
	body := []byte("payload=foo")
	expected := "v0=" + webhooks.ComputeHMAC([]byte("ssec"), []byte("v0:"+ts+":"+string(body)), webhooks.SHA256)
	if !webhooks.VerifySlack([]byte("ssec"), body, ts, expected, 0) {
		t.Fatal("expected match")
	}
}

func TestVerifySlackOldTimestampRejected(t *testing.T) {
	ts := strconv.FormatInt(time.Now().Unix()-1000, 10)
	if webhooks.VerifySlack([]byte("ssec"), []byte("x"), ts, "v0=anything", 5*time.Minute) {
		t.Fatal("expected reject")
	}
}

func TestVerifySlackBadSignature(t *testing.T) {
	ts := strconv.FormatInt(time.Now().Unix(), 10)
	if webhooks.VerifySlack([]byte("ssec"), []byte("x"), ts, "v0=deadbeef", 0) {
		t.Fatal("expected reject")
	}
}

func TestVerifySlackNonNumericTimestamp(t *testing.T) {
	if webhooks.VerifySlack([]byte("ssec"), []byte("x"), "notanumber", "v0=abc", 0) {
		t.Fatal("expected reject")
	}
}
