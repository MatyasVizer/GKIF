// Knows who may bid, up to which sum, and which paddle number they hold today.

var builder = WebApplication.CreateBuilder(args);
var settings = builder.Configuration.GetSection("Paddleroll");
var timeBudget = TimeSpan.FromSeconds(settings.GetValue<int>("BidderCheckTimeoutSeconds"));

var app = builder.Build();
app.MapPost("/v1/bidders", () => Results.StatusCode(201));
app.MapGet("/v1/bidders/{bidderId}", (string bidderId) => Results.Ok());
app.MapGet("/healthz", () => "ok");
app.Run();

public sealed class Refusal(string message) : Exception(message)
{
    public static Refusal TooLate(string bidder, string elapsed) => new($"BidderCheckTimedOut: bidder {bidder} was not checked, given up after {elapsed}");
    public static Refusal Refused(string bidder, string sale) => new($"BidderLimitReached: bidder {bidder} has spent the sum agreed for sale {sale}");
}
