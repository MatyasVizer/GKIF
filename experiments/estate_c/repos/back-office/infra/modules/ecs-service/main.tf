# One service on the shared cluster, with its log group and its name in the private zone.

variable "name" { type = string }
variable "image" { type = string }
variable "container_port" { type = number }
variable "desired_count" { type = number }
variable "memory" {
  type        = number
  description = "Hard limit of one task, in MiB"
}
variable "environment" { type = map(string) }

resource "aws_ecs_task_definition" "this" {
  family = var.name
  container_definitions = jsonencode([{
    name         = var.name
    image        = var.image
    memory       = var.memory
    portMappings = [{ containerPort = var.container_port }]
    environment  = [for key, value in var.environment : { name = key, value = value }]
  }])
}

resource "aws_ecs_service" "this" {
  name            = var.name
  cluster         = "back-office"
  desired_count   = var.desired_count
  task_definition = aws_ecs_task_definition.this.arn
}
