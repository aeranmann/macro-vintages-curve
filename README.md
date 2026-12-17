Point-in-Time Macro Revisions & the US Treasury Curve (v1.0)

An empirical event study testing whether US macro releases -- and trailing revision dispersion -- predict t+1 post-print drift in US Treasury Futures (ZT, ZF, ZN, ZB) and DV01-weighted 2s10s, after stripping out revision look-ahead bias.

Treasury curve: Just a curve of T, time to maturity of the bond/ time until govt pays you back against the yield (annual interest rate) the govt pays for each maturity. Usually, higher T means higher yield hence we get a slope upwards from left to right. 


1. Point-in-time Database (vintages.py):
- Downloaded 16 years of revision history for US Jobs (PAYEMS), Inflation (CPIAUCSL), and Retail Sales (RSAFS). 
- Built a date filter (get_snapshot) so that on any historical day, the code only sees the numbers that were actually public on that day -- blocking future edits from sneaking into the test.
- Verified with Pytest (test_blocks_future_revision() and test_real_data_has_no_future_leaks()).

2. News & Revision Extractor (signals.py):
- Walks through every monthly release day from 2010-2026 and splits the news into 2 numbers: print_t and rev_t. It then calculates rev_vol_t.
- print_t = "How many new jobs were added last month?" 
e.g: Yesterday the spreadsheet stopped at March. Today, April appears. print_t is just print_t = (april job number - march job number).
- rev_t = "Did the govt change its mind about March?" 
In that exact same report, the govt quietly edits March's number because late surveys came in. rev_t is just rev_t = (March new number - March old number from yesterday).
- rev_vol_t = "How sloppy have govt edits been recently?" rev_vol_t is the past 12-month rolling standard deviation of rev_t. 
A concrete example of these:
Suppose on Thursday 4th May 2023 the March number for jobs is 158,000k. Then on Friday 5th May 2023, the new monthly report is released and March number of jobs is now 158,050k. And because April is over that can now be added too and so April number for jobs is 158,200k. Then rev_t = +50k and print_t = April_number - March_number so print_t = +200k, rev_t = +50k



We look back at the last 12 months worth of rev_t edits and measure their standard deviation. high rev_vol_t means huge revisions which means traders may not trust today's new number as much.
- Verified with Pytest (test_rolling_std_has_no_lookahead_bias()) that changing 2024-2026 numbers doesnt change a single decimal of rev_vol_t before 2024.

3. US Treasury Futures Data:
Right now, we have the news (jobs, inflation, retail sales). Now we need to see how US govt bonds reacted to that news.

- What is a Treasury Future? (ZT, ZF, ZN, ZB)
When the US govt borrows money, it issues bonds that pay back in 2 yrs (ZT), 5 yrs (ZF), 10 yrs (ZN) and 30 yrs (ZB). Traders bet on the prices of these bonds using contracts called Futures.
Good economic news -> bond prices go down (strong jobs/inflation -> interest rates stay high -> old bonds paying lower interest rates become less valuable).
- We pulled 16.5 yrs (June 2010 - Dec 2026) worth of daily prices and trading volume for every individual quarterly contract (ZT, ZF, ZN, ZB) via Databento and saved locally.
- load_futures() filters out multi-leg spread rows (UD) and cleans the timestamps into normal calendar dates.

4. Contract Switching & Building 2s10s (rolls.py)

- The contract problem: Every 3 months (March (H), June (M), Sept (U), Dec (Z)), an old futures contract expires and traders switch to the next one. On the same day, 2 contracts trade at different prices. If we just glue them together, the price jump looks like fake profit or loss.
- How build_continuous_returns() fixes it:
    - Firstly, it calculates each individual contract's daily return against its own yesterday close, so switching contracts can never create a fake price jump.
    - Secondly, to pick which contract to hold on day t, it looks at which contract had the highest trading volume yesterday t-1, avoiding lookahead bias.
- What is hedge ratio and 2s10s? (build_curve_panel()):
    - A 10-year bond (ZN) moves roughly 3x to 5x more in price than a 2-year bond (ZT) when interest rates budge.
    - Using the last 60 days of volatility (shifted by 1 day so there is no look-ahead),                        hedge_ratio = vol_zn / vol_zt scales ZT up so it carries same risk as ZN. 
    - 2s10s = (hedge_ratio * ZT_return) - ZN_return, measures whether short-term bonds and long-term bonds move apart from each other (a curve steepener), rather than moving up and down together.
- If bond price falls, its yield rises; if a bond price rises, its yield falls!
- We need hedge ratio because for example lets say we think a surprise jobs report is going to steepen the curve (so 2-year bond prices go up relative to 10-year bond prices). So lets say we buy 1 contract of ZT and sell 1 contract of ZN. Now on 2026-12-04, returns moved: +0.1614% for ZT; +0.5339% for ZN. So our PnL would be           0.1614 - 0.5339 = -0.2725%. This means we would lose money! This is because ZN was 3.23x more sensitive to interest rates than ZT. So by multiplying ZT's return by hedge_ratio = 3.23, we buy 3.23 units of ZT for every 1 unit of ZN we sell. this makes our PnL almost 0, so we are neutral there so if both bonds rise or fall together in parallel we are hedged and no longer have that risk at that time. We ONLY make or lose money if ZT and ZN move differently from each other -- giving us a pure bet on the shape of the curve (2s10s).

- We verified with test_rolls.py that switching contracts creates 0.0 fake return and future prices never leak into past hedge ratios.

5. Lining up news with Post-Print Bond returns (study.py)
- We used Z-scores because Jobs (PAYEMS) are measured in 1000s while Inflation (CPIAUCSL) is a percentage. So converting each number into a rolling Z-score (using strictly past releases up to t-1) puts all 3 reports on the same "how surprising was today?" scale.
- We start at t+1 because on release morning (t), prices jump in milliseconds before a human or daily-close model can trade. build_event_dataset() lines up each release day t with bond returns starting at t+1 (the next trading day) through t+5, testing whether markets keep drifting AFTER the initial dust settles.

6. To do:
- Run Newey–West regressions (run_event_regressions) to test our 3 pre-committed predictions in PREDICTIONS.md:
    - does print_z predict t+1,...,t+5 bond drift?
    - does rev_z (prior month revision) predict t+1,...,t+5 bond drift?
    - does high rev_vol_t (messy recent revisions) weaken the market's reaction to print_z?
- Compare our leak-free results against a "cheated" run using today's final revised data, and run placebo, outlier, bootstrap, and trading-cost audits.
