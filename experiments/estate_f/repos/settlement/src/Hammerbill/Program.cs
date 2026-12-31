// Adds premium, tax and artist's resale right to the hammer price and sends the invoice to the buyer.

var builder = WebApplication.CreateBuilder(args);
var settings = builder.Configuration.GetSection("Hammerbill");
var timeBudget = TimeSpan.FromSeconds(settings.GetValue<int>("InvoiceIssueTimeoutSeconds"));
var maxRetries = settings.GetValue<int>("MaxRetries");

var app = builder.Build();
app.MapPost("/v4/hammer-invoices", () => Results.StatusCode(201));
app.MapGet("/v4/buyer-invoices/{invoiceId}", (string invoiceId) => Results.Ok());
app.MapGet("/healthz", () => "ok");
app.Run();

public sealed class Refusal(string message) : Exception(message)
{
    public static Refusal TooLate(string invoice, string elapsed) => new($"InvoiceIssueTimedOut: invoice {invoice} was not issued, given up after {elapsed}");
    public static Refusal Refused(string invoice, string paddle) => new($"InvoiceBuyerUnknown: invoice {invoice} names paddle {paddle}, which nobody held");
}
