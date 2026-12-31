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

job "price-list" {
  datacenters = ["head-office"]
  type        = "service"

  group "price-list" {
    count = local.instances[var.environment]

    network {
      port "main" {
        static = 4630
      }
    }

    service {
      name = "price-list"
      port = "main"
      check {
        type     = "http"
        path     = "/up"
        interval = "15s"
        timeout  = "2s"
      }
    }

    task "price-list" {
      driver = "docker"

      config {
        image = "images.wraxholme.example/price-list:6.0.9"
        ports = ["main"]
      }

      env {
        APP_ENV = var.environment
      }

      resources {
        cpu    = 400
        memory = 512
      }
    }
  }
}
