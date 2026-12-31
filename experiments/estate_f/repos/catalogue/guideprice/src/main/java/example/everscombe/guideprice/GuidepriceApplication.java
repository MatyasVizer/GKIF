package example.everscombe.guideprice;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.web.bind.annotation.*;

/** Suggests a low and a high estimate from what similar things have fetched before. */
@SpringBootApplication
@RestController
public class GuidepriceApplication {

    @Value("${guideprice.comparisonTimeoutSeconds}")
    private int timeBudget;

    public static void main(String[] args) {
        SpringApplication.run(GuidepriceApplication.class, args);
    }

    @PostMapping("/v1/estimates")
    public void create() {
    }

    @GetMapping("/v1/estimates/{estimateId}")
    public void read(@PathVariable String estimateId) {
    }

    static IllegalStateException tooLate(String estimate, String elapsed) {
        return new IllegalStateException("ComparisonTimedOut: estimate " + estimate + " found no end, given up after " + elapsed);
    }

    static IllegalStateException refused(String estimate, String count) {
        return new IllegalStateException("ComparisonTooThin: estimate " + estimate + " rests on " + count + " past sales only");
    }
}
