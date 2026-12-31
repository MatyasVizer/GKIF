package controllers

import javax.inject.Inject
import play.api.Configuration
import play.api.mvc.*
import scala.concurrent.duration.*

/** Records what a seller hands in, on which terms, and prints the receipt. */
class Consigndesk @Inject() (cc: ControllerComponents, config: Configuration) extends AbstractController(cc):

  private val timeBudget = config.get[Int]("consigndesk.consignmentIntakeTimeoutSeconds").seconds

  def create() = Action(Created)

  def read(consignmentId: String) = Action(Ok)

  def cancel(consignmentId: String) = Action(NoContent)

  def health = Action(Ok("ok"))

  private def tooLate(consignment: String, elapsed: String) =
    IllegalStateException(s"ConsignmentSaveTimedOut: consignment ${consignment} was not saved, given up after ${elapsed}")

  private def refused(consignment: String, seller: String) =
    IllegalStateException(s"ConsignmentTermsMissing: consignment ${consignment} has no signed terms from ${seller}")
