module "courier_booking" {
  source = "../modules/ecs-service"

  name           = "courier-booking"
  image          = "containers.quillhaven.example/courier-booking:2026.9.4"
  container_port = 7726
  desired_count  = 1
  memory         = 416

  environment = {
    PICKUP_CONFIRM_TIMEOUT_MS = "80000"
    OUTBOUND_RETRIES          = "0"
    SAMPLE_REGISTRATION_URL   = "http://sample-registration.k8s.quillhaven.internal:6110"
    LOG_LEVEL                 = "debug"
    MAX_REQUEST_BYTES         = "2097152"
    REQUESTS_PER_MINUTE       = "150"
  }
}
