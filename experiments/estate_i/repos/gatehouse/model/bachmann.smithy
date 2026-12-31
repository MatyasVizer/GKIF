$version: "2"

namespace example.stavelund.bachmann

/// Sells day, week and season passes, at the windows and on the web, and writes them on to the cards.
service Bachmann {
    version: "9.4.7"
    operations: [CreatePassOrder, GetPassOrder, CancelPassOrder]
}

@http(method: "POST", uri: "/v2/pass-orders", code: 201)
operation CreatePassOrder {
    input := {}
}

@http(method: "GET", uri: "/v2/pass-orders/{order_id}", code: 200)
operation GetPassOrder {
    input := {
        @required
        @httpLabel
        order_id: String
}
}

@http(method: "DELETE", uri: "/v2/pass-orders/{order_id}", code: 204)
operation CancelPassOrder {
    input := {
        @required
        @httpLabel
        order_id: String
}
}
