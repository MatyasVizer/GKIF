resource "kubernetes_deployment_v1" "program" {
  for_each = var.programs

  metadata {
    name      = each.key
    namespace = var.stage
  }

  spec {
    replicas = each.value.copies

    selector {
      match_labels = { program = each.key }
    }

    template {
      metadata {
        labels = { program = each.key }
      }

      spec {
        container {
          name  = each.key
          image = "${each.value.image}:${each.value.release}"

          port {
            container_port = each.value.port
          }

          env {
            name  = "STAGE"
            value = var.stage
          }

          resources {
            limits = { memory = "${each.value.memory_mib}Mi" }
          }
        }
      }
    }
  }
}

resource "kubernetes_service_v1" "program" {
  for_each = var.programs

  metadata {
    name      = each.key
    namespace = var.stage
  }

  spec {
    selector = { program = each.key }

    port {
      port        = each.value.port
      target_port = each.value.port
    }
  }
}
