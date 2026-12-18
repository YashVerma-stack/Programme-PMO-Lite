# Data issues log

Made by the tool from the CSV files. As of 2027-02-15.

| File | Row | Problem | What the tool does |
|---|---|---|---|
| sessions.csv | SE13 | date '26/01/2027': date was written as DD/MM/YYYY, read as day/month | Correct: Corrected to 2027-01-26 with a note. The original text is kept. |
| sessions.csv | SE33 | programme P4 is not in programmes.csv (city is 'Unknown') | Block: Blocked: left out of the calendar and all checks |
| sessions.csv | SE01 | attendance 30 is above expected 24 | Flag: Flagged on the session calendar |
| sessions.csv | SE03 | Saturday is a weekend in UAE | Flag: Flagged on the session calendar |
| sessions.csv | SE11 | within 2 weeks of quarter-end: managers may be pulled out (watch attendance) | Flag: Flagged on the session calendar |
| sessions.csv | SE16 | Ramadan (expected, subject to moon sighting): must end by 14:00, this ends 18:00 | Flag: Flagged on the session calendar |
| sessions.csv | SE24 | Friday is a weekend in KSA | Flag: Flagged on the session calendar |
| sessions.csv | SE26 | Founding Day: no sessions allowed | Flag: Flagged on the session calendar |
| sessions.csv | SE32 | faculty F05 is not in faculty.csv | Flag: Flagged on the session calendar |
| sessions.csv | SE34 | Faculty Helen's Saudi clearance ends 2027-02-28, session is 2027-03-03 | Flag: Flagged on the session calendar |
| sessions.csv | SE02 | F02 is also booked on 2027-01-19 in Abu Dhabi (SE12) | Flag: Flagged on the session calendar |
| sessions.csv | SE12 | F02 is also booked on 2027-01-19 in Dubai (SE02) | Flag: Flagged on the session calendar |
| milestones.csv | M18 | actual date 2027-02-20 is a Saturday, a weekend in KSA | Flag: Flagged on the milestone table |
| raid_log.csv | A005 and X005 | ID number 5 is used more than once | Flag: Flagged. Rows kept because the full ID is still unique. |
| raid_log.csv | number 9 | ID number 9 is missing from the sequence | Flag: Flagged. A row may be missing from the file. |
| raid_log.csv | R001 | overdue by 5 days | Flag: Flagged on the RAID log and the weekly action list |
| raid_log.csv | I004 | overdue by 10 days | Flag: Flagged on the RAID log and the weekly action list |
| raid_log.csv | I004 | no owner | Flag: Flagged on the RAID log and the weekly action list |
| raid_log.csv | A005 | overdue by 6 days | Flag: Flagged on the RAID log and the weekly action list |
| raid_log.csv | A008 | overdue by 3 days | Flag: Flagged on the RAID log and the weekly action list |
| raid_log.csv | X005 | decision has no priority | Note: Accepted: decisions do not need a priority |
| one_to_one_requests.csv | R013 | F01 2027-W07: requested 6 + booked 3 = 9h, capacity 6h | Flag: Flagged as overload on the capacity page |
