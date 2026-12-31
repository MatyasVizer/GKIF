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

job "workshop-queue" {
  datacenters = ["head-office"]
  type        = "service"

  group "workshop-queue" {
    count = local.instances[var.environment]

    network {
      port "main" {
        static = 4720
      }
    }

    service {
      name = "workshop-queue"
      port = "main"
      check {
        type     = "http"
        path     = "/up"
        interval = "15s"
        timeout  = "2s"
      }
    }

    task "workshop-queue" {
      driver = "docker"

      config {
        image = "images.wraxholme.example/workshop-queue:1.9.11"
        ports = ["main"]
      }

      env {
        MIX_ENV = var.environment
      }

      resources {
        cpu    = 400
        memory = 704
      }
    }
  }
}
