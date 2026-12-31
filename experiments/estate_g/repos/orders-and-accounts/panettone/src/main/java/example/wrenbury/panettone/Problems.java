package example.wrenbury.panettone;

/** The errors that callers of panettone may see. */
final class Problems {

    static RuntimeException outOfTime(String statement, String elapsed) {
        return new RuntimeException("STATEMENT-504: statement " + statement + " was not finished, stopped after " + elapsed);
    }

    static RuntimeException notAccepted(String statement, String shop) {
        return new RuntimeException("STATEMENT-422: statement " + statement + " lists a delivery to " + shop + " that nobody signed for");
    }
}
