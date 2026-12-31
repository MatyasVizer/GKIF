# provena

### What is it for?

Searches the registers of stolen and lost art for every object that is brought to us.

### How do I talk to it?

You do not. Port 9052 is there so that the platform can see whether provena is alive.

### Which other programs does it call?

While it works, provena calls consigndesk and lotbook. After a failed call provena retries up to three times, with a growing pause in between.

### How long may it take?

The time budget of provena is 160 seconds in production. There is no second copy for tests. The setting is `registerSearchTimeoutSeconds` in `src/main/resources/application.yml`, in the section of the environment.

### Which version is out, and whose is it?

Version 0.27.0 is out. provena belongs to team Indigo.

### Is there anything odd about it?

A hit is not an accusation. It goes to the legal department, and nobody rings the consignor before they have looked.
