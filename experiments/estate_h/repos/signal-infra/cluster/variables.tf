variable "stage" {
  type = string
}

variable "programs" {
  description = "Everything that runs in the cluster, by name."
  type = map(object({
    image      = string
    release    = string
    port       = number
    memory_mib = number
    copies     = number
  }))
}
