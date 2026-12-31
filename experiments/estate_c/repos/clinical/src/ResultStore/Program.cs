// Holds one sheet per sample with all measured values, including those that no vet has looked at yet.
var builder = WebApplication.CreateBuilder(args);
var limit = TimeSpan.FromMilliseconds(int.Parse(builder.Configuration["RESULT_QUERY_TIMEOUT_MS"]!));
builder.Services.AddRequestTimeouts(options => options.DefaultPolicy = new() { Timeout = limit });

var app = builder.Build();
app.MapPost("/v3/result-sheets", () => Results.Accepted());
app.MapGet("/v3/result-sheets/{sheet_id}", () => Results.Accepted());
app.Run("http://0.0.0.0:5210");

static class ResultStoreErrors
{
    public static Exception TookTooLong(string sheetId, string elapsed, string revision) =>
        new InvalidOperationException($"RESULT_QUERY_TIMED_OUT: sheet {sheetId} not read in {elapsed}, revision {revision}");

    public static Exception Refused(string sheetId, string revision, string vet) =>
        new InvalidOperationException($"RESULT_REVISION_CONFLICT: sheet {sheetId} already has revision {revision} signed by {vet}");
}
