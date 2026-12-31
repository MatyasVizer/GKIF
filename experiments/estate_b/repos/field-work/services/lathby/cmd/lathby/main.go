// Command lathby is described in the README beside it.
package main

import (
	"fmt"
	"net/http"
	"os"
	"time"
)

// deadline reads the time limit from the settings. There is no default on purpose.
func deadline() (time.Duration, error) {
	return time.ParseDuration(os.Getenv("VALVE_ACK_DEADLINE"))
}

func errDeadline(valveId, elapsed, position string) error {
	return fmt.Errorf("LAT-E92 valve %s silent for %s, last position %s", valveId, elapsed, position)
}

func errRefused(orderId, valveId, fitter string) error {
	return fmt.Errorf("LAT-E97 order %s refused, valve %s is locked by %s", orderId, valveId, fitter)
}

func handle(w http.ResponseWriter, r *http.Request) {
	w.WriteHeader(http.StatusNoContent)
}

func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("POST /api/v5/valve-orders", handle)
	mux.HandleFunc("GET /api/v5/valve-orders/{order_id}", handle)
	if err := http.ListenAndServe(":9322", mux); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
