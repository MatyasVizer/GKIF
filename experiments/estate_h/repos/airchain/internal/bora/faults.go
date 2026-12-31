// Package bora holds what bora has to say when something goes wrong.
package bora

import "fmt"

// WaitedTooLong is written to the log and sent to the caller.
func WaitedTooLong(mount, elapsed string) error {
	return fmt.Errorf("MNT1207: mount %s did not open, waited %s", mount, elapsed)
}

// Refused is written to the log and sent to the caller.
func Refused(mount, studio string) error {
	return fmt.Errorf("MNT1215: mount %s is already fed by studio %s", mount, studio)
}
