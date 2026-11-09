package satruntime

import (
	"context"
	"fmt"
	"net"
	"net/http"
)

// Healthcheck asks the runtime listening on listenAddr whether it is ready,
// so images can declare a HEALTHCHECK without shipping curl.
func Healthcheck(ctx context.Context, listenAddr string) error {
	url, err := readyURL(listenAddr)
	if err != nil {
		return err
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, url, nil)
	if err != nil {
		return err
	}
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		return err
	}
	_ = resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("%s returned %s", url, resp.Status)
	}
	return nil
}

// readyURL is /readyz on listenAddr, reached over loopback when the
// listener binds every address.
func readyURL(listenAddr string) (string, error) {
	host, port, err := net.SplitHostPort(listenAddr)
	if err != nil {
		return "", fmt.Errorf("%s: %w", EnvListenAddr, err)
	}
	return "http://" + net.JoinHostPort(dialable(host), port) + "/readyz", nil
}

// dialable maps an unspecified listen host to the loopback address that
// reaches it.
func dialable(host string) string {
	switch host {
	case "", "0.0.0.0":
		return "127.0.0.1"
	case "::":
		return "::1"
	}
	return host
}
