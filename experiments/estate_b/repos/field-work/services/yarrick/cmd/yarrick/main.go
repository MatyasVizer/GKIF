// Command yarrick is described in the README beside it.
package main

import (
	"fmt"
	"net/http"
	"os"
	"time"
)

// deadline reads the time limit from the settings. There is no default on purpose.
func deadline() (time.Duration, error) {
	return time.ParseDuration(os.Getenv("VISIT_PLAN_DEADLINE"))
}

func errDeadline(day, elapsed, openVisits string) error {
	return fmt.Errorf("YAR-E81 plan for %s not finished in %s, %s visits open", day, elapsed, openVisits)
}

func errRefused(visitId string) error {
	return fmt.Errorf("YAR-E88 visit %s announced to the member and cannot move", visitId)
}

func handle(w http.ResponseWriter, r *http.Request) {
	w.WriteHeader(http.StatusNoContent)
}

func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("POST /api/v2/field-visits", handle)
	mux.HandleFunc("GET /api/v2/field-visits/{visit_id}/plan", handle)
	mux.HandleFunc("DELETE /api/v2/field-visits/{visit_id}", handle)
	if err := http.ListenAndServe(":9310", mux); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
