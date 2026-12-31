// Package chinook holds what chinook has to say when something goes wrong.
package chinook

import "fmt"

// WaitedTooLong is written to the log and sent to the caller.
func WaitedTooLong(cue, studio, elapsed string) error {
	return fmt.Errorf("CUE1108: cue %s did not start in studio %s, waited %s", cue, studio, elapsed)
}

// Refused is written to the log and sent to the caller.
func Refused(cue, studio string) error {
	return fmt.Errorf("CUE1121: cue %s points to audio that is not on the disk of studio %s", cue, studio)
}
