package example.stavelund.munter

class Faults {
    static String timedOut(String gate, String card, String elapsed) {
        "mu:turnstile-undecided: gate ${gate} got no decision for card ${card} within ${elapsed}"
    }
    static String refused(String card, String gate) {
        "mu:card-twice: card ${card} was used at gate ${gate} while already on the lift"
    }
}
