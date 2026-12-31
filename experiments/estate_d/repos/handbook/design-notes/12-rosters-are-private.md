# 12. Rosters are private

*Question:* may the gate know who is on duty?

*Answer:* no. checkin-api may not call crew-roster.

A gate is a computer in a cabin that anybody can walk into. Rosters contain names, telephone numbers and sick leave.

The gate shows the name of the ship instead. crew-roster accepts a body of up to 8 MiB, because the office uploads a season at once, and that file must never pass through the terminal.

---

*Last edited: 2026-10-05*
