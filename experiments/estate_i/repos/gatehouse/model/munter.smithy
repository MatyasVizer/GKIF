$version: "2"

namespace example.stavelund.munter

/// Decides at each turnstile whether the card in somebody's pocket lets them through.
service Munter {
    version: "5.12.4"
    operations: [CreateGateScan, GetGateScan]
}

@http(method: "POST", uri: "/v4/gate-scans", code: 201)
operation CreateGateScan {
    input := {}
}

@http(method: "GET", uri: "/v4/admissions/{scan_id}", code: 200)
operation GetGateScan {
    input := {
        @required
        @httpLabel
        scan_id: String
}
}
