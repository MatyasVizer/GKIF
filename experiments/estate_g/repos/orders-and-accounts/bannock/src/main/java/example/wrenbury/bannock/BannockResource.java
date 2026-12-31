package example.wrenbury.bannock;

import jakarta.ws.rs.*;
import jakarta.ws.rs.core.Response;
import java.time.Duration;
import org.eclipse.microprofile.config.inject.ConfigProperty;

/** Takes the daily orders of the shops and closes the book before the first dough is mixed. */
@Path("/")
public class BannockResource {

    @ConfigProperty(name = "bannock.order-save-timeout")
    Duration timeLimit;

    @ConfigProperty(name = "bannock.max-retries")
    int maxRetries;

    @POST
    @Path("/v4/shop-orders")
    public Response create() {
        return Response.status(201).build();
    }

    @GET
    @Path("/v4/shop-orders/{order_no}")
    public Response read(@PathParam("order_no") String orderNo) {
        return Response.status(200).build();
    }
}
