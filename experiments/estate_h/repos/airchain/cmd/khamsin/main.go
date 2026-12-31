// Command khamsin. Fetches the reports of the news agencies and sorts them for the bulletins.
package main

import (
	"context"
	"log"
	"net/http"
	"os"
	"strconv"
	"time"
)

func main() {
	maxWait, err := time.ParseDuration(os.Getenv("AGENCY_FETCH_MAX_WAIT"))
	if err != nil {
		log.Fatal(err)
	}
	retries, err := strconv.Atoi(os.Getenv("MAX_RETRIES"))
	if err != nil {
		log.Fatal(err)
	}
	go alive()
	for {
		for attempt := 0; attempt <= retries; attempt++ {
			ctx, cancel := context.WithTimeout(context.Background(), maxWait)
			err := fetch(ctx)
			cancel()
			if err == nil {
				break
			}
			log.Print(err)
		}
		time.Sleep(time.Minute)
	}
}

// alive answers systemd's question whether the program is still there.
func alive() {
	log.Fatal(http.ListenAndServe(":21130", http.NotFoundHandler()))
}

func fetch(ctx context.Context) error {
	return ctx.Err()
}
