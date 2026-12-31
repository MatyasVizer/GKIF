// Pays the sellers once the buyers have paid, less our commission.

var builder = WebApplication.CreateBuilder(args);
var settings = builder.Configuration.GetSection("Sellerpay");
var timeBudget = TimeSpan.FromSeconds(settings.GetValue<int>("BankTransferTimeoutSeconds"));
var maxRetries = settings.GetValue<int>("MaxRetries");

var app = builder.Build();
app.MapPost("/v2/payouts", () => Results.StatusCode(201));
app.MapGet("/v2/payouts/{payoutId}", (string payoutId) => Results.Ok());
app.MapDelete("/v2/payouts/{payoutId}", (string payoutId) => Results.NoContent());
app.MapGet("/healthz", () => "ok");
app.Run();

public sealed class Refusal(string message) : Exception(message)
{
    public static Refusal TooLate(string payout, string elapsed) => new($"BankTransferTimedOut: payout {payout} was not confirmed, given up after {elapsed}");
    public static Refusal Refused(string payout, string lot) => new($"PayoutSaleUnpaid: payout {payout} waits for the buyer of lot {lot}");
}
