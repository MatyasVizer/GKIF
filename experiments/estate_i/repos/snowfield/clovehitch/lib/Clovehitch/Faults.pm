package Clovehitch::Faults;
use strict;
use warnings;

sub timed_out {
    my ($night, $elapsed) = @_;
    return "cl:plan-unfinished: plan for $night was not finished within $elapsed";
}

sub refused {
    my ($slope, $night) = @_;
    return "cl:slope-closed: slope $slope is closed and was left out of the plan for $night";
}

1;
