package example.quillhaven.analyserbridge;

import java.time.Duration;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.*;

/** Speaks the dialects of the instruments on the bench and turns what they print into runs that the rest of the platform understands. */
@RestController
class AnalyserBridgeApplication {

    /** There is no default, so that a missing setting stops the start. */
    @Value("${INSTRUMENT_RUN_TIME_LIMIT}")
    Duration limit;

    @Value("${OUTBOUND_RETRIES}")
    int outboundRetries;

    @PostMapping("/v5/instrument-runs")
    void create() {
        // The work is done in the domain module.
    }

    @GetMapping("/v5/instrument-runs/{runId}")
    void get() {
        // The work is done in the domain module.
    }

    static IllegalStateException tookTooLong(String runId, String instrument, String elapsed) {
        return new IllegalStateException(
                "INSTRUMENT_RUN_TIMED_OUT: run %s from instrument %s not accepted within %s".formatted(runId, instrument, elapsed));
    }

    static IllegalStateException refused(String instrument, String dialect) {
        return new IllegalStateException(
                "INSTRUMENT_DIALECT_UNKNOWN: instrument %s speaks dialect %s, no driver loaded".formatted(instrument, dialect));
    }
}
