/// Messages of zeppelin, code first.

String timedOut(String page, String elapsed) => 'ze:page-incomplete: page ${page} was not filled within ${elapsed}';

String refused(String plan) => 'ze:plan-past: visit plan ${plan} is for a day that has gone';
