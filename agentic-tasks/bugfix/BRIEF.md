<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
You have a small Python library in `repo/` (package `roomsched`, a meeting-room booking schedule; times are minutes since midnight). Two users sent these reports:

1. "I can't book back-to-back meetings. 09:00-10:00 followed by 10:00-11:00 gets refused as a conflict."
2. "After I cancel a meeting and then book a new one, one of my other meetings vanishes from the schedule, and cancelling by id sometimes removes the wrong thing."

Find the causes and fix them in the code (not in the tests). Booking ids must stay unique and a number is never handed out twice, even after the booking that had it was cancelled (the first booking gets 1, each new one the next number up). Rescheduling keeps the booking's id, and a refused move changes nothing. Keep the public API as it is. Do not add dependencies; standard library only.

You can check your work with `python -m unittest discover -s tests -v` run inside `repo/`; those tests must keep passing. Add tests of your own for the cases you fixed if you like.
