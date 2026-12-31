package controllers

import javax.inject.Inject
import play.api.Configuration
import play.api.mvc.*
import scala.concurrent.duration.*

/** Finds a carrier for sold and unsold objects, orders the crate and prepares the export papers. */
class Cratework @Inject() (cc: ControllerComponents, config: Configuration) extends AbstractController(cc):

  private val timeBudget = config.get[Int]("cratework.carrierOfferTimeoutSeconds").seconds
  private val maxRetries = config.get[Int]("cratework.maxRetries")

  def create() = Action(Created)

  def read(shipmentId: String) = Action(Ok)

  def health = Action(Ok("ok"))

  private def tooLate(shipment: String, elapsed: String) =
    IllegalStateException(s"CarrierOfferTimedOut: shipment ${shipment} got no offer, given up after ${elapsed}")

  private def refused(shipment: String, material: String) =
    IllegalStateException(s"ShipmentPermitNeeded: shipment ${shipment} contains ${material} and needs a permit")
