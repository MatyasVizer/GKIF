package example.stavelund.turkshead

class Faults {
    static String timedOut(String day, String elapsed) {
        "tu:books-open: day ${day} was not closed within ${elapsed}"
    }
    static String refused(String till, String amount) {
        "tu:till-differs: till ${till} differs from the bank by ${amount}"
    }
}
