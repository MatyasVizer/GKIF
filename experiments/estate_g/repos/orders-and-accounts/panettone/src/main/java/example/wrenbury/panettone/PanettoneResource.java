package example.wrenbury.panettone;

import jakarta.ws.rs.*;
import jakarta.ws.rs.core.Response;
import java.time.Duration;
import org.eclipse.microprofile.config.inject.ConfigProperty;

/** Writes each shop a weekly statement of what was delivered, what came back and what is owed. */
@Path("/")
public class PanettoneResource {

    @ConfigProperty(name = "panettone.statement-run-timeout")
    Duration timeLimit;

    @ConfigProperty(name = "panettone.max-retries")
    int maxRetries;

    @POST
    @Path("/v2/statements")
    public Response create() {
        return Response.status(201).build();
    }

    @GET
    @Path("/v2/statements/{statement_no}")
    public Response read(@PathParam("statement_no") String statementNo) {
        return Response.status(200).build();
    }
}
