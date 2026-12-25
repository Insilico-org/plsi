"""The numbers PLSI's behaviour is tuned by, outside research (plsi.research.tuning): change them here, never in the
module that uses them."""

from __future__ import annotations

from datetime import timedelta

# Setup timing (plsi.feedback): a longer gap between two marks is a pause, and only this much of it counts as time
# on the stage.
IDLE_GAP_MIN = 60

# Monthly means (plsi.life.daily, plsi.life.meals): the fewest days, or nights, a calendar month rests on.
MONTH_MIN_DAYS = 15

# The wearable store (plsi.life.wearables): a source with no day for longer than this has stopped syncing; the days
# before the last one that make the user's usual value.
STALE_DAYS = 3
USUAL_DAYS = 28

# Reconcile at ingest (plsi.life.reconcile): a stated value this close to a document's value of the same test is
# that value.
STATED_WINDOW = timedelta(days=31)

# Apple Health medications (plsi.life.importers): a read this many days long or longer shows which weekdays a
# schedule covers.
APPLE_WEEKDAYS_FROM = 14

# Methylation clocks (plsi.doctor, plsi.clockenv): one pip or uv install, the packages being large; one clocks run,
# which loads its imputation references.
PIP_TIMEOUT_S = 1800
CLOCKS_RUN_TIMEOUT_S = 900
