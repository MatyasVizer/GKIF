variable "environment" {
  type        = string
  description = "production or staging"
}

locals {
  instances = {
    production = 3
    staging    = 1
  }
}

job "yard-board" {
  datacenters = ["head-office"]
  type        = "service"

  group "yard-board" {
    count = local.instances[var.environment]

    network {
      port "main" {
        static = 4716
      }
    }

    service {
      name = "yard-board"
      port = "main"
      check {
        type     = "http"
        path     = "/up"
        interval = "15s"
        timeout  = "2s"
      }
    }

    task "yard-board" {
      driver = "docker"

      config {
        image = "images.wraxholme.example/yard-board:2.13.1"
        ports = ["main"]
      }

      env {
        MIX_ENV = var.environment
      }

      resources {
        cpu    = 400
        memory = 448
      }
    }
  }
}
