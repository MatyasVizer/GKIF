// Command mossop is described in the README beside it.
package main

import (
	"fmt"
	"net/http"
	"os"
	"time"
)

// deadline reads the time limit from the settings. There is no default on purpose.
func deadline() (time.Duration, error) {
	return time.ParseDuration(os.Getenv("ALARM_SEND_DEADLINE"))
}

func errDeadline(alarmId, street, elapsed string) error {
	return fmt.Errorf("MOS-E26 alarm %s for street %s not delivered in %s", alarmId, street, elapsed)
}

func errRefused(alarmId, street string) error {
	return fmt.Errorf("MOS-E29 alarm %s names unknown street %s", alarmId, street)
}

func handle(w http.ResponseWriter, r *http.Request) {
	w.WriteHeader(http.StatusNoContent)
}

func main() {
	mux := http.NewServeMux()
	if err := http.ListenAndServe(":9337", mux); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
