# Station snapshots, Sep 10 to Oct 31 2026 (third-party archive)

`cambridge_snapshots.csv.gz` holds the status of the 101 Cambridge Bluebikes stations about every 12 minutes,
from 3:03 a.m. on Sep 10 to 7:49 p.m. on Oct 31, 2026 (598,853 rows, 6,042 snapshots). It overlaps the
September and October trip files. Our own logger (`data/station_status`) only starts on Nov 17.

**Source.** Monthly Parquet exports from <https://github.com/MaxHalford/bike-sharing-history>, which records the
public Bluebikes GBFS feed:
- <https://storage.googleapis.com/bike-sharing-history/boston/bluebikes/2026/Sep.parquet>
- <https://storage.googleapis.com/bike-sharing-history/boston/bluebikes/2026/Oct.parquet>

Downloaded on Dec 1, 2026. That project states no licence and describes its collection as best-effort.
The underlying data is Bluebikes' public feed.

**What we kept.** Rows for the 101 Cambridge stations (matched on `short_name`), from Sep 10 on.
The archive starts on Sep 9, so Sep 10 is the first service day with a 3 a.m. snapshot. Sep 10 itself still has
long gaps until 4:47 p.m.; coverage is steady from Sep 11.

**Columns.** `short_name`, `capacity`, `num_bikes_available`, `num_bikes_disabled`, `num_docks_available`,
`num_docks_disabled`, `is_installed`, `is_renting`, `is_returning`, and `t`, the snapshot time in Boston
local time (the archive's commit time, converted from UTC; it runs about 2 minutes behind the feed).

**Known gaps of more than an hour.** Sep 10 (3:03 to 8:11 a.m., 8:11 a.m. to 12:29 p.m., 12:29 to 3:08 p.m.,
3:08 to 4:47 p.m.), Sep 11 (3:31 to 5:28 a.m.), Sep 30 (3:13 to 10:37 a.m.), Oct 21 (3:02 to 5:27 a.m. and
8:38 a.m. to 12:27 p.m.).

**Check against the trip files.** Between consecutive snapshots, the change in a station's bikes
(available plus disabled) equals drop-offs minus pickups exactly in 78% of intervals with any activity, and
within one bike in 96%.

Three stations opened during the period, so their rows start late: M32102 (Oct 2), M32103 (Oct 14), M32104 (Oct 21).
