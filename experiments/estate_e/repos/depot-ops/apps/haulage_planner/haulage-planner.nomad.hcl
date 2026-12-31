variable "environment" {
  type        = string
  description = "production or staging"
}

locals {
  instances = {
    production = 2
    staging    = 1
  }
}

job "haulage-planner" {
  datacenters = ["head-office"]
  type        = "service"

  group "haulage-planner" {
    count = local.instances[var.environment]

    network {
      port "main" {
        static = 4730
      }
    }

    service {
      name = "haulage-planner"
      port = "main"
      check {
        type     = "http"
        path     = "/up"
        interval = "15s"
        timeout  = "2s"
      }
    }

    task "haulage-planner" {
      driver = "docker"

      config {
        image = "images.wraxholme.example/haulage-planner:4.5.0"
        ports = ["main"]
      }

      env {
        MIX_ENV = var.environment
      }

      resources {
        cpu    = 400
        memory = 1664
      }
    }
  }
}
