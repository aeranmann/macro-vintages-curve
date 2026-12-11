Point-in-Time Macro Revisions & the US Treasury Curve (v1.0)

An empirical event study testing whether US macro releases -- and trailing revision dispersion -- predict (t + 1) post-print drift in US Treasury Futures (ZT, ZF, ZN, ZB) and DV01-weighted 2s10s, after stripping out revision look-ahead bias.


1. Point-in-time Database (vintages.py):
- Downloaded 16 years of revision history for US Jobs (PAYEMS), Inflation (CPIAUCSL), and Retail Sales (RSAFS). 
- Built a date filter (get_snapshot) so that on any historical day, the code only sees the numbers that were actually public on that day -- blocking future edits from sneaking into the test
- Verified with Pytest (test_no_lookahead.py)

2. News & Revision Extractor (signals.py):
- Walks through every monthly release day from 2010-2026 and splits the news into 2 numbers: print_t and rev_t. It then calculates rev_vol_t.
- print_t = "How many new jobs were added last month?" 
e.g: Yesterday the spreadsheet stopped at March. Today, April appears. print_t is just print_t = (april job number - march job number).
- rev_t = "Did the govt change its mind about March?" 
In that exact same report, the govt quietly edits March's number because late surveys came in. rev_t is just rev_t = (March new number - March old number from yesterday)
- rev_vol_t = "How sloppy have govt edits been recently?" 
We look back at the last 12 months worth of rev_t edits and measure their standard deviation. high rev_vol_t means huge revisions which means traders may not trust today's new number as much.

3. To do:
Right now, we have the news (jobs, inflation, retail sales). Now we need to see how US govt bonds reacted to that news.

- What is a Treasury Future? (ZT, ZF, ZN, ZB)
When the US govt borrows money, it issues bonds that pay back in 2 yrs (ZT), 5 yrs (ZF), 10 yrs (ZN) and 30 yrs (ZB). Traders bet on the prices of these bonds using contracts called Futures.
Good economic news -> bond prices go down (strong jobs/inflation -> interest rates stay high -> old bonds paying lower interest rates become less valuable)


