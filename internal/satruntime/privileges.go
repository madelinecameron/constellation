package satruntime

import (
	"errors"
	"fmt"
	"io/fs"
	"os"
	"syscall"
)

// Users a runtime started as root runs itself and the connector as. Each
// user's group has the same ID.
const (
	RuntimeUID   = 10001
	ConnectorUID = 10002
)

// connectorCredential is the identity a runtime started as root gives the
// connector: its own user and group and no supplementary groups.
var connectorCredential = &syscall.Credential{Uid: ConnectorUID, Gid: ConnectorUID, Groups: []uint32{}}

// asRuntimeUser runs f with the effective user ID RuntimeUID, so a root
// runtime without CAP_DAC_OVERRIDE can read a credentials file that only
// RuntimeUID may read.
func asRuntimeUser(f func() error) error {
	if err := syscall.Setresuid(-1, RuntimeUID, -1); err != nil {
		return fmt.Errorf("switching to uid %d: %w", RuntimeUID, err)
	}
	ferr := f()
	if err := syscall.Setresuid(-1, 0, -1); err != nil {
		return fmt.Errorf("switching back to uid 0: %w", err)
	}
	return ferr
}

// checkConnectorCannotRead returns an error if ConnectorUID, without
// supplementary groups, can open path. It drops the supplementary groups
// of a root runtime for good.
func checkConnectorCannotRead(path string) error {
	if err := syscall.Setgroups([]int{}); err != nil {
		return fmt.Errorf("dropping supplementary groups: %w", err)
	}
	if err := syscall.Setresgid(-1, ConnectorUID, -1); err != nil {
		return fmt.Errorf("switching to gid %d: %w", ConnectorUID, err)
	}
	if err := syscall.Setresuid(-1, ConnectorUID, -1); err != nil {
		return fmt.Errorf("switching to uid %d: %w", ConnectorUID, err)
	}
	f, openErr := os.Open(path)
	if openErr == nil {
		_ = f.Close()
	}
	if err := syscall.Setresuid(-1, 0, -1); err != nil {
		return fmt.Errorf("switching back to uid 0: %w", err)
	}
	if err := syscall.Setresgid(-1, 0, -1); err != nil {
		return fmt.Errorf("switching back to gid 0: %w", err)
	}
	switch {
	case openErr == nil:
		return fmt.Errorf("%s is readable by the connector's uid %d; make it readable by uid %d only (chown %d, chmod 0400)",
			path, ConnectorUID, RuntimeUID, RuntimeUID)
	case errors.Is(openErr, fs.ErrPermission):
		return nil
	default:
		return fmt.Errorf("checking the connector cannot read %s: %w", path, openErr)
	}
}

// dropPrivileges permanently gives up root for RuntimeUID. The real user
// ID becomes ConnectorUID, which lets the runtime signal the connector;
// with the effective and saved IDs RuntimeUID, the connector can neither
// trace nor read the runtime, nor become RuntimeUID. Go applies these
// calls to every thread.
func dropPrivileges() error {
	if err := syscall.Setgroups([]int{}); err != nil {
		return fmt.Errorf("dropping supplementary groups: %w", err)
	}
	if err := syscall.Setresgid(RuntimeUID, RuntimeUID, RuntimeUID); err != nil {
		return fmt.Errorf("switching to gid %d: %w", RuntimeUID, err)
	}
	if err := syscall.Setresuid(ConnectorUID, RuntimeUID, RuntimeUID); err != nil {
		return fmt.Errorf("switching to uid %d: %w", RuntimeUID, err)
	}
	if syscall.Setuid(0) == nil {
		return errors.New("could become root again after dropping privileges")
	}
	return nil
}

// DropRoot permanently gives up root for RuntimeUID and its group, without
// supplementary groups, for helpers such as the healthcheck that docker
// exec starts as the container's user, root. It does nothing when the
// process is not root.
func DropRoot() error {
	if os.Getuid() != 0 && os.Geteuid() != 0 {
		return nil
	}
	if err := syscall.Setgroups([]int{}); err != nil {
		return fmt.Errorf("dropping supplementary groups: %w", err)
	}
	if err := syscall.Setresgid(RuntimeUID, RuntimeUID, RuntimeUID); err != nil {
		return fmt.Errorf("switching to gid %d: %w", RuntimeUID, err)
	}
	if err := syscall.Setresuid(RuntimeUID, RuntimeUID, RuntimeUID); err != nil {
		return fmt.Errorf("switching to uid %d: %w", RuntimeUID, err)
	}
	return nil
}
