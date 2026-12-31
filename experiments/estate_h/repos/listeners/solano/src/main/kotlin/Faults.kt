package example.calderwick.solano

class Fault(message: String) : Exception(message)

fun waitedTooLong(screen: String, elapsed: String) = Fault("APP4207: screen $screen was not filled, waited $elapsed")

fun refused(request: String, listener: String) = Fault("APP4218: song request $request was the tenth from listener $listener today")
