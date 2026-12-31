# During the sale

The auctioneer sells about two lots in a minute. Speak to the clerk first and look at the screen second.

## gavel

!!! failure "BidAcceptTimedOut"
    The time budget of gavel was used up. See whether everything gavel asks for answers is healthy.

Tell the clerk beside the rostrum to slow the sale down. Then see which lot is open: a famous one draws a crowd of onlookers, and the onlookers can be moved to the picture-only stream.

Production has 8 replicas of gavel. Each replica gets 3 GiB of memory and is restarted when it wants more.

The time budget of gavel is 1200 milliseconds in production and 3500 milliseconds in staging. If the number looks wrong, compare `BidAcceptTimeoutMs` with what is deployed.

`BidBelowIncrement` is an answer and no failure. Leave it alone.

Not solved within the hour? Page Ochre, the owner of gavel.

## paddleroll

!!! failure "BidderCheckTimedOut"
    The time budget of paddleroll was used up. The cause is in paddleroll or in its database.

Look at the identity bureau's status page. While the bureau is down, the front desk may admit people it knows by sight and enter them afterwards.

Production has 3 replicas of paddleroll. Each replica gets 1 GiB of memory and is restarted when it wants more.

The time budget of paddleroll is 7 seconds in production and 19 seconds in staging. If the number looks wrong, compare `BidderCheckTimeoutSeconds` with what is deployed.

`BidderLimitReached` is an answer and no failure. Leave it alone.

Not solved within the hour? Page Ochre, the owner of paddleroll.

## frontroom

!!! failure "UpstreamAnswerTimedOut"
    The time budget of frontroom was used up. See whether everything frontroom asks for answers is healthy.

Switch the site to the printed catalogue, which is a set of plain files. Visitors can still read, and bidders can ring the telephone desk.

Production has 6 replicas of frontroom. Each replica gets 1 GiB of memory and is restarted when it wants more.

The time budget of frontroom is 10 seconds in production and 27 seconds in staging. If the number looks wrong, compare `upstreamAnswerTimeoutSeconds` with what is deployed.

`WatchlistFull` is an answer and no failure. Leave it alone.

Not solved within the hour? Page Madder, the owner of frontroom.

## wantlist

!!! failure "AlertRunTimedOut"
    The time budget of wantlist was used up. See whether everything wantlist asks for answers is healthy.

Search the wishes for one that fits everything, such as a single letter. Pause that wish and the next run goes through.

Production has 2 replicas of wantlist. Each replica gets 0.5 GiB of memory and is restarted when it wants more.

The time budget of wantlist is 150 seconds in production. There is no second copy for tests. If the number looks wrong, compare `AlertRunTimeoutSeconds` with what is deployed.

`AlertAddressBounced` is an answer and no failure. Leave it alone.

Not solved within the hour? Page Madder, the owner of wantlist.

---

*Page reviewed 2026-12-22*
