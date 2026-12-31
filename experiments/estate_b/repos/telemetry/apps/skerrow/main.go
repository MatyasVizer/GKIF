// Command skerrow is described in the README beside it.
package main

import (
	"fmt"
	"net/http"
	"os"
	"time"
)

// deadline reads the time limit from the settings. There is no default on purpose.
func deadline() (time.Duration, error) {
	return time.ParseDuration(os.Getenv("CHECK_STEP_DEADLINE"))
}

func errDeadline(rule, entryId, elapsed string) error {
	return fmt.Errorf("SKR-E21 check %s on entry %s stopped after %s", rule, entryId, elapsed)
}

func errRefused(rule, meterClass string) error {
	return fmt.Errorf("SKR-E38 rule %s has no threshold for meter class %s", rule, meterClass)
}

func handle(w http.ResponseWriter, r *http.Request) {
	w.WriteHeader(http.StatusNoContent)
}

func main() {
	mux := http.NewServeMux()
	if err := http.ListenAndServe(":8124", mux); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
