// Finds results that a machine should not release on its own and puts them in front of a vet.
var builder = WebApplication.CreateBuilder(args);
var limit = TimeSpan.FromMilliseconds(int.Parse(builder.Configuration["REVIEW_CASE_TIMEOUT_MS"]!));
builder.Services.AddRequestTimeouts(options => options.DefaultPolicy = new() { Timeout = limit });

var app = builder.Build();
app.Run("http://0.0.0.0:5238");

static class ReviewQueueErrors
{
    public static Exception TookTooLong(string caseId, string elapsed, string step) =>
        new InvalidOperationException($"REVIEW_STEP_TIMED_OUT: case {caseId} put back after {elapsed}, step {step} unfinished");

    public static Exception Refused(string caseId, string species) =>
        new InvalidOperationException($"REVIEW_NO_VET_QUALIFIED: case {caseId} needs a vet for {species}, none signed in");
}
