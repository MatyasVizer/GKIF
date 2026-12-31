variable "environment" {
  type        = string
  description = "production, there is no other"
}

locals {
  instances = {
    production = 2
  }
}

job "machine-pulse" {
  datacenters = ["head-office"]
  type        = "service"

  group "machine-pulse" {
    count = local.instances[var.environment]

    network {
      port "main" {
        static = 4740
      }
    }

    service {
      name = "machine-pulse"
      port = "main"
      check {
        type     = "tcp"
        interval = "15s"
        timeout  = "2s"
      }
    }

    task "machine-pulse" {
      driver = "docker"

      config {
        image = "images.wraxholme.example/machine-pulse:0.43.0"
        ports = ["main"]
      }

      env {
        MIX_ENV = var.environment
      }

      resources {
        cpu    = 400
        memory = 320
      }
    }
  }
}
