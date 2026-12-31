// Command tambrel is described in the README beside it.
package main

import (
	"fmt"
	"net/http"
	"os"
	"time"
)

// deadline reads the time limit from the settings. There is no default on purpose.
func deadline() (time.Duration, error) {
	return time.ParseDuration(os.Getenv("INTAKE_REQUEST_DEADLINE"))
}

func errDeadline(readingId, collector, elapsed string) error {
	return fmt.Errorf("TAM-E17 reading %s from collector %s not stored in %s", readingId, collector, elapsed)
}

func errRefused(collector, keyId string) error {
	return fmt.Errorf("TAM-E31 signature of collector %s does not match key %s", collector, keyId)
}

func handle(w http.ResponseWriter, r *http.Request) {
	w.WriteHeader(http.StatusNoContent)
}

func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("POST /api/v1/meter-readings", handle)
	mux.HandleFunc("GET /api/v1/meter-readings/{reading_id}", handle)
	if err := http.ListenAndServe(":8110", mux); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
