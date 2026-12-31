// Takes bids from the room, the telephones and the internet, puts them in order and tells the auctioneer who leads.

var builder = WebApplication.CreateBuilder(args);
var settings = builder.Configuration.GetSection("Gavel");
var timeBudget = TimeSpan.FromMilliseconds(settings.GetValue<int>("BidAcceptTimeoutMs"));

var app = builder.Build();
app.MapPost("/v3/sales/{saleId}/bids", (string saleId) => Results.StatusCode(201));
app.MapGet("/v3/sales/{saleId}/bids/{bidId}", (string saleId, string bidId) => Results.Ok());
app.MapGet("/healthz", () => "ok");
app.Run();

public sealed class Refusal(string message) : Exception(message)
{
    public static Refusal TooLate(string bid, string lot, string elapsed) => new($"BidAcceptTimedOut: bid {bid} on lot {lot} was not placed, given up after {elapsed}");
    public static Refusal Refused(string bid, string lot) => new($"BidBelowIncrement: bid {bid} is lower than the next step for lot {lot}");
}
