package example.everscombe.lotbook;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.web.bind.annotation.*;

/** Holds the description, the photographs and the condition report of everything we sell or have sold. */
@SpringBootApplication
@RestController
public class LotbookApplication {

    @Value("${lotbook.lotQueryTimeoutSeconds}")
    private int timeBudget;

    public static void main(String[] args) {
        SpringApplication.run(LotbookApplication.class, args);
    }

    @PostMapping("/v5/lots")
    public void create() {
    }

    @GetMapping("/v5/lots/{lotId}/full-entry")
    public void read(@PathVariable String lotId) {
    }

    static IllegalStateException tooLate(String lot, String elapsed) {
        return new IllegalStateException("LotQueryTimedOut: lot " + lot + " could not be read, given up after " + elapsed);
    }

    static IllegalStateException refused(String lot, String sale) {
        return new IllegalStateException("LotAlreadySold: lot " + lot + " went under the hammer in sale " + sale);
    }
}
