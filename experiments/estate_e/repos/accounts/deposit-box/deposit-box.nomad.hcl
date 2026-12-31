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

job "deposit-box" {
  datacenters = ["head-office"]
  type        = "service"

  group "deposit-box" {
    count = local.instances[var.environment]

    network {
      port "main" {
        static = 4820
      }
    }

    service {
      name = "deposit-box"
      port = "main"
      check {
        type     = "http"
        path     = "/up"
        interval = "15s"
        timeout  = "2s"
      }
    }

    task "deposit-box" {
      driver = "docker"

      config {
        image = "images.wraxholme.example/deposit-box:5.6.1"
        ports = ["main"]
      }

      env {
        APP_ENV = var.environment
      }

      resources {
        cpu    = 400
        memory = 384
      }
    }
  }
}
