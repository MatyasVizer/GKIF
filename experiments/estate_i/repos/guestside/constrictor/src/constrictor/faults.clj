(ns constrictor.faults)

(defn timed-out [rental elapsed]
  (format "co:fitting-not-saved: rental %s was not saved within %s" rental elapsed))

(defn refused [size rental]
  (format "co:stock-gone: no boot of size %s is left for rental %s" size rental))
