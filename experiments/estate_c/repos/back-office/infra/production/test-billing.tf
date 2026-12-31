module "test_billing" {
  source = "../modules/ecs-service"

  name           = "test-billing"
  image          = "containers.quillhaven.example/test-billing:2026.12.0"
  container_port = 7710
  desired_count  = 2
  memory         = 544

  environment = {
    ACCOUNT_POSTING_TIMEOUT_MS = "22000"
    OUTBOUND_RETRIES           = "3"
    REPORT_COMPOSER_URL        = "http://report-composer.k8s.quillhaven.internal:4415"
    RESULT_STORE_URL           = "http://result-store.k8s.quillhaven.internal:5210"
    LOG_LEVEL                  = "info"
    MAX_REQUEST_BYTES          = "3145728"
  }
}
