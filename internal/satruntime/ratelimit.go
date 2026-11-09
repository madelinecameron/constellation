package satruntime

import (
	"sync"
	"time"
)

// rateLimiter is a token bucket holding up to perMinute tokens, refilled
// continuously at perMinute per minute.
type rateLimiter struct {
	mu       sync.Mutex
	capacity float64
	perSec   float64
	tokens   float64
	last     time.Time
	now      func() time.Time
}

func newRateLimiter(perMinute int, now func() time.Time) *rateLimiter {
	return &rateLimiter{
		capacity: float64(perMinute),
		perSec:   float64(perMinute) / 60,
		tokens:   float64(perMinute),
		last:     now(),
		now:      now,
	}
}

// take spends one token. When none is left it reports how long until one
// is.
func (l *rateLimiter) take() (bool, time.Duration) {
	l.mu.Lock()
	defer l.mu.Unlock()
	now := l.now()
	if elapsed := now.Sub(l.last).Seconds(); elapsed > 0 {
		l.tokens = min(l.capacity, l.tokens+elapsed*l.perSec)
	}
	l.last = now
	if l.tokens >= 1 {
		l.tokens--
		return true, 0
	}
	wait := time.Duration((1 - l.tokens) / l.perSec * float64(time.Second))
	return false, wait
}

// refund returns a token taken for a call that did not run.
func (l *rateLimiter) refund() {
	l.mu.Lock()
	defer l.mu.Unlock()
	l.tokens = min(l.capacity, l.tokens+1)
}
