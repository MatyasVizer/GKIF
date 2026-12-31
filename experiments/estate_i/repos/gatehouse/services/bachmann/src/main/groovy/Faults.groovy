package example.stavelund.bachmann

class Faults {
    static String timedOut(String order, String elapsed) {
        "ba:sale-unsettled: pass order ${order} was not paid and written within ${elapsed}"
    }
    static String refused(String card, String order) {
        "ba:card-spoiled: card ${card} for order ${order} could not be written"
    }
}
