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

job "invoice-press" {
  datacenters = ["head-office"]
  type        = "service"

  group "invoice-press" {
    count = local.instances[var.environment]

    network {
      port "main" {
        static = 4810
      }
    }

    service {
      name = "invoice-press"
      port = "main"
      check {
        type     = "http"
        path     = "/up"
        interval = "15s"
        timeout  = "2s"
      }
    }

    task "invoice-press" {
      driver = "docker"

      config {
        image = "images.wraxholme.example/invoice-press:2.21.6"
        ports = ["main"]
      }

      env {
        APP_ENV = var.environment
      }

      resources {
        cpu    = 400
        memory = 960
      }
    }
  }
}
