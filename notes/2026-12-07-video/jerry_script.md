# Jerry's video script (slides 1–6, about 2:10)

Defines the terms Laura uses without explaining (failure curves, stochastic, the 14 test
days). Gives no starting-level results (Laura's) and no truck results (Sarah's).

---

**Slide 1 — Title (0:00–0:12)**
Hi, I'm Jerry, with Laura and Sarah. Bluebikes is owned by 13 Boston-area cities and run by
Lyft. At Cambridge's 101 stations, riders often find no bike, or no free dock.

**Slide 2 — Approach (0:12–0:25)**
We work in four steps: hourly demand at every station, a failure curve for each station, then
two optimizations: Laura's starting bikes and Sarah's truck routes. Every plan is scored by
replaying real trips.

**Slide 3 — The data (0:25–0:49)**
We use two public sources. Trip files give one row per ride, which is demand, but never how
many bikes a station had. A station snapshot archive, about every 12 minutes, gives bikes and
open docks: when stations sat empty or full, and the 830 bikes in Cambridge at 3 a.m. Our own
logger adds a week in November, which Laura's first chart uses.

**Slide 4 — Demand (0:49–1:17)**
That's 379,096 trips from September 11 to October 31: 37 days to train, 14 held out to test.
The graph is rides per hour across Cambridge. Weekdays have two rush peaks. At 8 a.m., 566
bikes arrive and only 475 leave, so bikes pile up where people work: Ames Street gains 90 from
7 to 10. At 5 p.m. it flips, and more bikes leave than arrive. Weekends, the dashed line, have
one wide afternoon hump.

**Slide 5 — Failure curves (1:17–1:53)**
The failure curve turns that demand into one number per station: expected failed rentals plus
returns for the day, given its bikes at 3 a.m. Each hour is a birth-death chain, solved
exactly, averaged over the training days; that's Laura's stochastic version. Here's Porter
Square on a weekday. Along the bottom, bikes at 3 a.m.; up the side, expected failures. Start
it empty and about 18 fail; full, about 16. The best start is 11 bikes, at about 12 and a half.
The MIP uses these curves to put each bike where it prevents the most failures.

**Slide 6 — The simulator (1:53–2:12)**
To judge plans, we replay all 103,445 held-out trips in order. No bike is a failed rental; no
dock, and the rider rides to the nearest free one. Laura's starting levels all face these same
riders, and Sarah replays October riders in half-hour steps to count bikes off target. Over to
Laura.

---

About 354 words, roughly 2:10 at a steady pace.
