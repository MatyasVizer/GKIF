variable "environment" {
  type        = string
  description = "production, there is no other"
}

locals {
  instances = {
    production = 2
  }
}

job "credit-watch" {
  datacenters = ["head-office"]
  type        = "service"

  group "credit-watch" {
    count = local.instances[var.environment]

    network {
      port "main" {
        static = 4830
      }
    }

    service {
      name = "credit-watch"
      port = "main"
      check {
        type     = "tcp"
        interval = "15s"
        timeout  = "2s"
      }
    }

    task "credit-watch" {
      driver = "docker"

      config {
        image = "images.wraxholme.example/credit-watch:0.16.4"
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
