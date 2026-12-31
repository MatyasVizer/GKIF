package example.calderwick.zephyr

class Fault(message: String) : Exception(message)

fun waitedTooLong(listener: String, elapsed: String) = Fault("LSN4101: listener $listener was not signed in, waited $elapsed")

fun refused(listener: String) = Fault("LSN4113: listener $listener has asked to be forgotten")
