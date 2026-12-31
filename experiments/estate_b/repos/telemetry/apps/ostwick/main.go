// Command ostwick is described in the README beside it.
package main

import (
	"fmt"
	"net/http"
	"os"
	"time"
)

// deadline reads the time limit from the settings. There is no default on purpose.
func deadline() (time.Duration, error) {
	return time.ParseDuration(os.Getenv("ARCHIVE_QUERY_DEADLINE"))
}

func errDeadline(meterId, elapsed string) error {
	return fmt.Errorf("OST-E09 query for meter %s cancelled at %s", meterId, elapsed)
}

func errRefused(entryId, earlierId string) error {
	return fmt.Errorf("OST-E12 entry %s refers to missing entry %s", entryId, earlierId)
}

func handle(w http.ResponseWriter, r *http.Request) {
	w.WriteHeader(http.StatusNoContent)
}

func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("POST /api/v3/archive-entries", handle)
	mux.HandleFunc("GET /api/v3/archive-entries/{entry_id}", handle)
	if err := http.ListenAndServe(":8131", mux); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
