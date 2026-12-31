module "reagent_stock" {
  source = "../modules/ecs-service"

  name           = "reagent-stock"
  image          = "containers.quillhaven.example/reagent-stock:2026.10.2"
  container_port = 7741
  desired_count  = 1
  memory         = 288

  environment = {
    SHELF_COUNT_TIMEOUT_MS = "33000"
    OUTBOUND_RETRIES       = "2"
    TEST_BILLING_URL       = "http://test-billing.ecs.quillhaven.internal:7710"
    LOG_LEVEL              = "debug"
    REQUESTS_PER_MINUTE    = "540"
  }
}
