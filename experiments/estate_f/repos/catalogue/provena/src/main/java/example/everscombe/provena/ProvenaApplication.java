package example.everscombe.provena;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.web.bind.annotation.*;

/** Searches the registers of stolen and lost art for every object that is brought to us. */
@SpringBootApplication
@RestController
public class ProvenaApplication {

    @Value("${provena.registerSearchTimeoutSeconds}")
    private int timeBudget;

    @Value("${provena.maxRetries}")
    private int maxRetries;

    public static void main(String[] args) {
        SpringApplication.run(ProvenaApplication.class, args);
    }

    static IllegalStateException tooLate(String register, String elapsed) {
        return new IllegalStateException("RegisterSearchTimedOut: search in register " + register + " brought nothing, given up after " + elapsed);
    }

    static IllegalStateException refused(String object, String entry) {
        return new IllegalStateException("RegisterEntryFound: object " + object + " resembles entry " + entry);
    }
}
