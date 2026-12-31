variable "environment" {
  type        = string
  description = "production or staging"
}

locals {
  instances = {
    production = 4
    staging    = 1
  }
}

job "machine-register" {
  datacenters = ["head-office"]
  type        = "service"

  group "machine-register" {
    count = local.instances[var.environment]

    network {
      port "main" {
        static = 4620
      }
    }

    service {
      name = "machine-register"
      port = "main"
      check {
        type     = "http"
        path     = "/up"
        interval = "15s"
        timeout  = "2s"
      }
    }

    task "machine-register" {
      driver = "docker"

      config {
        image = "images.wraxholme.example/machine-register:3.7.0"
        ports = ["main"]
      }

      env {
        APP_ENV = var.environment
      }

      resources {
        cpu    = 400
        memory = 3072
      }
    }
  }
}
