// Knows which values are normal for which species, breed and age.
var builder = WebApplication.CreateBuilder(args);
var limit = TimeSpan.FromMilliseconds(int.Parse(builder.Configuration["RANGE_LOOKUP_TIMEOUT_MS"]!));
builder.Services.AddRequestTimeouts(options => options.DefaultPolicy = new() { Timeout = limit });

var app = builder.Build();
app.MapPost("/v1/normal-ranges", () => Results.Accepted());
app.MapGet("/v1/normal-ranges/{range_id}", () => Results.Accepted());
app.Run("http://0.0.0.0:5261");

static class ReferenceRangesErrors
{
    public static Exception TookTooLong(string species, string testCode, string elapsed) =>
        new InvalidOperationException($"RANGE_LOOKUP_TIMED_OUT: range for species {species} and test {testCode} not found in {elapsed}");

    public static Exception Refused(string firstTable, string secondTable, string species) =>
        new InvalidOperationException($"RANGE_TABLE_OVERLAP: tables {firstTable} and {secondTable} both cover species {species}");
}
