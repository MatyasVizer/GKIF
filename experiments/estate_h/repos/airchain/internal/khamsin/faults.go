// Package khamsin holds what khamsin has to say when something goes wrong.
package khamsin

import "fmt"

// WaitedTooLong is written to the log and sent to the caller.
func WaitedTooLong(agency, elapsed string) error {
	return fmt.Errorf("WIR1304: agency %s sent nothing, waited %s", agency, elapsed)
}

// Refused is written to the log and sent to the caller.
func Refused(report, agency string) error {
	return fmt.Errorf("WIR1319: report %s from agency %s has no time stamp", report, agency)
}
