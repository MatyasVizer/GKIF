(ns constrictor.core
  (:require [compojure.core :refer [defroutes GET POST DELETE]]
            [ring.adapter.jetty :refer [run-jetty]]))

(def cutoff-seconds
  (Long/parseLong (System/getenv "rental-booking-cutoff")))

(defroutes app
  (POST "/v1/rentals" [] {:status 201})
  (GET "/v1/rentals/:rental_id" [] {:status 200})
  (DELETE "/v1/rentals/:rental_id" [] {:status 204}))

(defn -main [& _]
  (run-jetty app {:port 6680}))
