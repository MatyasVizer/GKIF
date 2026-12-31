locals {
  # program = team that gets the call
  rota = {
    chinook    = "foxtrot"
    bora       = "kilo"
    khamsin    = "romeo"
    sirocco    = "foxtrot"
    tramontana = "tango"
    ostro      = "romeo"
    harmattan  = "tango"
    levanter   = "sierra"
    pampero    = "tango"
    zephyr     = "kilo"
    solano     = "kilo"
  }
}

data "pagerduty_escalation_policy" "team" {
  for_each = toset(values(local.rota))
  name     = each.key
}

resource "pagerduty_service" "program" {
  for_each          = local.rota
  name              = each.key
  escalation_policy = data.pagerduty_escalation_policy.team[each.value].id
}
