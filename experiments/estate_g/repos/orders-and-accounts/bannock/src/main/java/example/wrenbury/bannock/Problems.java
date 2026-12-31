package example.wrenbury.bannock;

/** The errors that callers of bannock may see. */
final class Problems {

    static RuntimeException outOfTime(String order, String elapsed) {
        return new RuntimeException("ORDER-504: order " + order + " was not saved, stopped after " + elapsed);
    }

    static RuntimeException notAccepted(String order, String day) {
        return new RuntimeException("ORDER-409: order " + order + " came in after the book for " + day + " was closed");
    }
}
