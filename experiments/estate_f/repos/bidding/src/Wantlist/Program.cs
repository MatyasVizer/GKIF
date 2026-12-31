// Compares new lots with what collectors told us they are looking for, and writes to them.

var builder = WebApplication.CreateBuilder(args);
var settings = builder.Configuration.GetSection("Wantlist");
var timeBudget = TimeSpan.FromSeconds(settings.GetValue<int>("AlertRunTimeoutSeconds"));
var maxRetries = settings.GetValue<int>("MaxRetries");
builder.Services.AddHostedService(services => new AlertRun(timeBudget, maxRetries));

var app = builder.Build();
app.MapGet("/healthz", () => "ok");
app.Run();

public sealed class Refusal(string message) : Exception(message)
{
    public static Refusal TooLate(string run, string elapsed) => new($"AlertRunTimedOut: run {run} was left unfinished, given up after {elapsed}");
    public static Refusal Refused(string collector, string day) => new($"AlertAddressBounced: letter to collector {collector} came back on {day}");
}

public sealed class AlertRun(TimeSpan timeBudget, int maxRetries) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stopping)
    {
        while (!stopping.IsCancellationRequested)
        {
            using var run = CancellationTokenSource.CreateLinkedTokenSource(stopping);
            run.CancelAfter(timeBudget);
            await Wishes.CompareAsync(maxRetries, run.Token);
        }
    }
}

public static class Wishes
{
    public static Task CompareAsync(int maxRetries, CancellationToken token) => Task.Delay(Timeout.Infinite, token);
}
