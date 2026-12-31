// Command bora. Turns the studio signal into the streams that phones, browsers and kitchen radios play.
package main

import (
	"log"
	"net/http"
	"os"
	"time"
)

func main() {
	maxWait, err := time.ParseDuration(os.Getenv("MOUNT_OPEN_MAX_WAIT"))
	if err != nil {
		log.Fatal(err)
	}

	mux := http.NewServeMux()
	mux.HandleFunc("POST /v1/mounts", answer(http.StatusCreated))
	mux.HandleFunc("GET /v1/mounts/{mount_id}", answer(http.StatusOK))
	server := &http.Server{Addr: ":21120", Handler: http.TimeoutHandler(mux, maxWait, "")}
	log.Fatal(server.ListenAndServe())
}

func answer(status int) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(status)
	}
}
