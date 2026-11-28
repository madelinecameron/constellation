package satruntime

import (
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"

	"github.com/madelinecameron/constellation/internal/credentials"
)

// maxCredentialsBytes caps the credentials file WriteCredentials accepts.
const maxCredentialsBytes = 1 << 20

// WriteCredentials reads a credentials file from r, checks it parses and
// puts it at path with mode 0400, owned by the calling user. It writes a
// temporary file next to path and renames it, so a runtime waiting for path
// never reads it half written. sat up runs it as RuntimeUID through docker
// exec, to put the credentials on the container's tmpfs.
func WriteCredentials(r io.Reader, path string) error {
	data, err := io.ReadAll(io.LimitReader(r, maxCredentialsBytes+1))
	if err != nil {
		return err
	}
	if len(data) > maxCredentialsBytes {
		return fmt.Errorf("credentials are larger than %d bytes", maxCredentialsBytes)
	}
	if _, err := credentials.Parse(data); err != nil {
		return err
	}
	tmp := filepath.Join(filepath.Dir(path), "."+filepath.Base(path)+".tmp")
	if err := os.Remove(tmp); err != nil && !errors.Is(err, os.ErrNotExist) {
		return err
	}
	f, err := os.OpenFile(tmp, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o400)
	if err != nil {
		return err
	}
	_, werr := f.Write(data)
	if cerr := f.Close(); werr == nil {
		werr = cerr
	}
	if werr == nil {
		werr = os.Rename(tmp, path)
	}
	if werr != nil {
		_ = os.Remove(tmp)
	}
	return werr
}
