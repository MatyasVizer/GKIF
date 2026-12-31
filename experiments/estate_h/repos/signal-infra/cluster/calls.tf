# A call that is not in this list is dropped by the cluster. The machines in the rack room come in by
# another way and are not listed here.
locals {
  calls = [
    { from = "sirocco", to = "tramontana" },
    { from = "ostro", to = "sirocco" },
    { from = "harmattan", to = "ostro" },
    { from = "levanter", to = "sirocco" },
    { from = "pampero", to = "tramontana" },
    { from = "pampero", to = "ostro" },
    { from = "solano", to = "sirocco" },
    { from = "solano", to = "zephyr" },
  ]
}

resource "kubernetes_network_policy_v1" "calls" {
  for_each = { for call in local.calls : "${call.from}-to-${call.to}" => call }

  metadata {
    name      = each.key
    namespace = var.stage
  }

  spec {
    policy_types = ["Ingress"]

    pod_selector {
      match_labels = { program = each.value.to }
    }

    ingress {
      from {
        pod_selector {
          match_labels = { program = each.value.from }
        }
      }
    }
  }
}
