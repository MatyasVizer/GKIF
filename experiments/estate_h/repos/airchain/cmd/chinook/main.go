// Command chinook. Starts the next item on air at the right moment, be it a song, a jingle or a recorded programme.
package main

import (
	"log"
	"net/http"
	"os"
	"strconv"
	"time"
)

func main() {
	maxWait, err := time.ParseDuration(os.Getenv("CUE_START_MAX_WAIT"))
	if err != nil {
		log.Fatal(err)
	}
	retries, err := strconv.Atoi(os.Getenv("MAX_RETRIES"))
	if err != nil {
		log.Fatal(err)
	}
	log.Printf("%d retries allowed", retries)

	mux := http.NewServeMux()
	mux.HandleFunc("POST /v2/cue-requests", answer(http.StatusCreated))
	mux.HandleFunc("GET /v2/cues/{cue_id}", answer(http.StatusOK))
	mux.HandleFunc("DELETE /v2/cues/{cue_id}", answer(http.StatusNoContent))
	server := &http.Server{Addr: ":21110", Handler: http.TimeoutHandler(mux, maxWait, "")}
	log.Fatal(server.ListenAndServe())
}

func answer(status int) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(status)
	}
}
