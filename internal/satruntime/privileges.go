package satruntime

import (
	"errors"
	"fmt"
	"io/fs"
	"os"
	"runtime"
	"strconv"
	"strings"
	"syscall"
	"unsafe"

	"golang.org/x/sys/unix"

	"github.com/madelinecameron/constellation/internal/credentials"
)

// Users a runtime started as root runs itself and the connector as. Each
// user's group has the same ID.
const (
	RuntimeUID   = credentials.RuntimeUID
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
//
// With keepNetAdmin the runtime keeps CAP_NET_ADMIN, and no other
// capability, in its permitted and effective sets, to update the egress
// rules. It never makes it inheritable or ambient, so nothing it starts
// gets it.
func dropPrivileges(keepNetAdmin bool) error {
	if err := syscall.Setgroups([]int{}); err != nil {
		return fmt.Errorf("dropping supplementary groups: %w", err)
	}
	if err := syscall.Setresgid(RuntimeUID, RuntimeUID, RuntimeUID); err != nil {
		return fmt.Errorf("switching to gid %d: %w", RuntimeUID, err)
	}
	if keepNetAdmin {
		if err := allThreadsPrctl(unix.PR_SET_KEEPCAPS, 1); err != nil {
			return fmt.Errorf("keeping capabilities across the switch to uid %d: %w", RuntimeUID, err)
		}
	}
	if err := syscall.Setresuid(ConnectorUID, RuntimeUID, RuntimeUID); err != nil {
		return fmt.Errorf("switching to uid %d: %w", RuntimeUID, err)
	}
	if keepNetAdmin {
		if err := allThreadsCapset(1 << unix.CAP_NET_ADMIN); err != nil {
			return fmt.Errorf("limiting capabilities to CAP_NET_ADMIN: %w", err)
		}
		if err := allThreadsPrctl(unix.PR_SET_KEEPCAPS, 0); err != nil {
			return err
		}
	}
	if syscall.Setuid(0) == nil {
		return errors.New("could become root again after dropping privileges")
	}
	return nil
}

// dropBoundingSet empties the capability bounding set, which the connector
// inherits, so that no program it runs can gain a capability, even in a
// container started without no-new-privileges. It needs CAP_SETPCAP and
// leaves the runtime's own permitted capabilities as they are.
func dropBoundingSet() error {
	last := unix.CAP_LAST_CAP
	if data, err := os.ReadFile("/proc/sys/kernel/cap_last_cap"); err == nil {
		if n, err := strconv.Atoi(strings.TrimSpace(string(data))); err == nil {
			last = n
		}
	}
	for c := 0; c <= last; c++ {
		if err := allThreadsPrctl(unix.PR_CAPBSET_DROP, uintptr(c)); err != nil {
			return fmt.Errorf("dropping capability %d from the bounding set (needs CAP_SETPCAP): %w", c, err)
		}
	}
	return nil
}

// forbidNewPrivileges sets no_new_privs, which the connector inherits, so
// that no setuid program it runs can change its user, even in a container
// started without no-new-privileges. Running as another user would take
// its sockets out of the egress rules, which match the connector's user.
func forbidNewPrivileges() error {
	if err := allThreadsPrctl(unix.PR_SET_NO_NEW_PRIVS, 1); err != nil {
		return fmt.Errorf("setting no_new_privs: %w", err)
	}
	return nil
}

// allThreadsPrctl and allThreadsCapset change per-thread state on every
// thread, as Go does for setuid. They fail with ENOTSUP in a binary built
// with cgo.
func allThreadsPrctl(option int, arg uintptr) error {
	if _, _, errno := syscall.AllThreadsSyscall(unix.SYS_PRCTL, uintptr(option), arg, 0); errno != 0 {
		return errno
	}
	return nil
}

// allThreadsCapset sets the permitted and effective capabilities to the
// lower 32 capabilities in mask and clears the inheritable ones.
func allThreadsCapset(mask uint32) error {
	hdr := unix.CapUserHeader{Version: unix.LINUX_CAPABILITY_VERSION_3}
	data := [2]unix.CapUserData{{Effective: mask, Permitted: mask}}
	_, _, errno := syscall.AllThreadsSyscall(unix.SYS_CAPSET, uintptr(unsafe.Pointer(&hdr)), uintptr(unsafe.Pointer(&data[0])), 0)
	runtime.KeepAlive(&hdr)
	runtime.KeepAlive(&data)
	if errno != 0 {
		return errno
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
