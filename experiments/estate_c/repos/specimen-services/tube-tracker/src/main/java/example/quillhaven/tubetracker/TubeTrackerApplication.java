package example.quillhaven.tubetracker;

import java.time.Duration;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

/** Reads the scans from the rack cameras and keeps the last known place of every tube in the building. */
@Component
class TubeTrackerApplication {

    /** There is no default, so that a missing setting stops the start. */
    @Value("${RACK_SCAN_TIME_LIMIT}")
    Duration limit;

    @Value("${OUTBOUND_RETRIES}")
    int outboundRetries;

    static IllegalStateException tookTooLong(String rack, String elapsed, String unread) {
        return new IllegalStateException(
                "RACK_SCAN_TIMED_OUT: rack %s abandoned after %s, %s positions unread".formatted(rack, elapsed, unread));
    }

    static IllegalStateException refused(String tubeId, String firstRack, String secondRack) {
        return new IllegalStateException(
                "RACK_SCAN_DUPLICATE_TUBE: tube %s seen in rack %s and rack %s".formatted(tubeId, firstRack, secondRack));
    }
}
