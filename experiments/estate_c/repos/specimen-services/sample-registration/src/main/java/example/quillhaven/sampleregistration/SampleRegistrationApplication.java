package example.quillhaven.sampleregistration;

import java.time.Duration;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.*;

/** Gives every tube that arrives a laboratory number and ties it to an animal, an owner and the tests that were ordered. */
@RestController
class SampleRegistrationApplication {

    /** There is no default, so that a missing setting stops the start. */
    @Value("${REGISTRATION_TIME_LIMIT}")
    Duration limit;

    @Value("${OUTBOUND_RETRIES}")
    int outboundRetries;

    @PostMapping("/v2/samples")
    void create() {
        // The work is done in the domain module.
    }

    @GetMapping("/v2/samples/{sampleId}")
    void get() {
        // The work is done in the domain module.
    }

    static IllegalStateException tookTooLong(String sampleId, String upstream, String elapsed) {
        return new IllegalStateException(
                "REGISTRATION_TIMED_OUT: sample %s not saved, %s silent after %s".formatted(sampleId, upstream, elapsed));
    }

    static IllegalStateException refused(String orderNo, String testCode) {
        return new IllegalStateException(
                "REGISTRATION_SPECIES_MISSING: order %s names test %s without a species".formatted(orderNo, testCode));
    }
}
