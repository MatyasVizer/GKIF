#!/usr/bin/perl
# Works out each afternoon which piste basher grooms which slope during the night.
use strict;
use warnings;
use lib 'lib';
use Clovehitch::Faults;
use Clovehitch::Version;
use Station::Pillar qw(read_pillar);

my $pillar = read_pillar('clovehitch');
my $cutoff = $pillar->{groomPlanCutoff};
my $resends = $pillar->{resendLimit};
my $prusik_url = $pillar->{upstreams}{prusik};
my $klemheist_url = $pillar->{upstreams}{klemheist};

# Health check for the monitoring host.
my $port = 6430;

plan_tonight($cutoff, $resends);
