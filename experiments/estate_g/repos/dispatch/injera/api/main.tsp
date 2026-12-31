import "@typespec/http";
import "@typespec/openapi";

using TypeSpec.Http;
using TypeSpec.OpenAPI;

/** Works out which van visits which shops, in which order, and prints the sheet for the driver. */
@service(#{ title: "injera" })
@info(#{ version: "5.5.4" })
@server("http://injera.wrenbury.internal:17410", "inside our network")
namespace Wrenbury.Injera;

/** ROUND-504, the time limit was reached */
model OutOfTime {
  @statusCode _: 504;
}

model Round {
  id: string;
}

/** Add a round */
@route("/v1/round-drafts")
@post
op create(@body round: Round): { @statusCode _: 201 } | OutOfTime;

/** Look up a round */
@route("/v1/delivery-rounds/{round_no}")
@get
op read(@path round_no: string): { @statusCode _: 200 } | OutOfTime;

/** Drop a round */
@route("/v1/delivery-rounds/{round_no}")
@delete
op cancel(@path round_no: string): { @statusCode _: 204 } | OutOfTime;
