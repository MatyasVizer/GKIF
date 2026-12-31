import "@typespec/http";
import "@typespec/openapi";

using TypeSpec.Http;
using TypeSpec.OpenAPI;

/** Knows where our crates are, from the loading bay to the back door of the shop and home again. */
@service(#{ title: "farinata" })
@info(#{ version: "7.3.3" })
@server("http://farinata.wrenbury.internal:17460", "inside our network")
namespace Wrenbury.Farinata;

/** CRATE-504, the time limit was reached */
model OutOfTime {
  @statusCode _: 504;
}

model Scan {
  id: string;
}

/** Add a scan */
@route("/v3/crate-scans")
@post
op create(@body scan: Scan): { @statusCode _: 201 } | OutOfTime;

/** Look up a scan */
@route("/v3/crate-scans/{scan_no}")
@get
op read(@path scan_no: string): { @statusCode _: 200 } | OutOfTime;
