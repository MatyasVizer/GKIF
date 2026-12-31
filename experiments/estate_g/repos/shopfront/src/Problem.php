<?php

namespace App;

/** Errors with a code, as they appear in the log. */
final class Problem extends \RuntimeException
{
    public static function outOfTime(string $part, string $elapsed): self
    {
        return new self("PAGE-504: part {$part} of the page stayed empty, stopped after {$elapsed}");
    }

    public static function notAccepted(string $shop, string $other): self
    {
        return new self("PAGE-403: shop {$shop} may not see the page of shop {$other}");
    }
}
