variable "environment" {
  type        = string
  description = "production or staging"
}

locals {
  instances = {
    production = 6
    staging    = 1
  }
}

job "hire-desk" {
  datacenters = ["head-office"]
  type        = "service"

  group "hire-desk" {
    count = local.instances[var.environment]

    network {
      port "main" {
        static = 4610
      }
    }

    service {
      name = "hire-desk"
      port = "main"
      check {
        type     = "http"
        path     = "/up"
        interval = "15s"
        timeout  = "2s"
      }
    }

    task "hire-desk" {
      driver = "docker"

      config {
        image = "images.wraxholme.example/hire-desk:10.5.0"
        ports = ["main"]
      }

      env {
        APP_ENV = var.environment
      }

      resources {
        cpu    = 400
        memory = 1280
      }
    }
  }
}
