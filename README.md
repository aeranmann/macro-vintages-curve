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
Suppose on Thursday 4th May 2023 the March number for jobs is 158,000k. Then on Friday 5th May 2023, the new monthly report is released and March number of jobs is now 158,050k. And because April is over that can now be added too and so April number for jobs is 158,200k. Then rev_t = +50k and print_t = April_number - March_number so print_t = +200k, rev_t = +50k.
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


6. Newey-West Regressions & Initial Findings (study.py):
- We standardised print_t and rev_t into leak-free expanding Z-scores (.expanding(12).mean().shift(1)) so jobs (1000s), CPI (%) and Retail Sales (%) sit on the same "How surprising was today?" scale.
- We converted rev_vol_t into a bounded 0-to-1 expanding percentile rank (rev_vol_rank) and included both rev_vol_rank and print_z * rev_vol_rank in the regression so extreme outliers (like 2020 COVID or annual February CPI seasonal-factor resets) don't distort interaction t-stats. Because when using Z-score, we ended up recording t-stats of -10 !!
- Ran OLS regressions with Newey-West HAC standard errors across t+1 through t+5 for ZT, ZF, ZN, ZB and 2s10s:
    - Headline prints (print_z): Mostly priced in instantly on release morning (t). PAYEMS shows zero post-print drift; RSAFS shows a brief t+1 pop (+4 bps on ZN, t = 5.77) that fades completely by t+3. 
    - Prior month revisions (rev_z): Shows a mild, multi-day negative drift on PAYEMS (t = -2.0 to -3.3 across ZF, ZN, ZB), meaning bond prices drift slightly lower (yields rise) over t+1..t+5 after upward back-month job revisions.
    - Revision Dispersion Interaction (print_z * rev_vol_rank): Confirms our second prediction -- interaction t-stats sit largely inside [-2, +2] noise across horizons, showing no durable drift edge when trailing trailing revisions are messy.
- Note on regression: To compare macro shocks fairly across different units--Jobs (PAYEMS in thousands) vs. Inflation (CPIAUCSL in %) and Retail Sales (RSAFS in %)--we standardise print_t and rev_t into leak-free expanding Z-scores (print_z and rev_z, computed strictly up to t-1). However, because trailing revision volatility (rev_vol_t) is a rolling standard deviation, extreme regimes like 2020 COVID payroll swings or annual February CPI seasonal-factor resets cause a raw Z-score of rev_vol_t to spike above +10 standard deviations, creating extreme OLS leverage in the interaction term (print_z * rev_vol). To prevent outliers from distorting the regression while preserving the exact ordering of calm vs. noisy revision regimes, we convert rev_vol_t into a bounded 0-to-1 expanding percentile rank (rev_vol_rank, shifted by t-1) before multiplying it with print_z.


7. Final Audits & Verdicts on PREDICTIONS.md (study.py & main.py):
- To wrap up the study and test all 3 pre-committed predictions, we added 2 final audit functions (compare_cheated_vs_point_in_time() and run_cost_audit()) and built main.py to export every table and chart reproducibly into results/.
- Why CPIAUCSL has 114 events (2016-2026) vs. 176-178 for PAYEMS and RSAFS:
    - Even though we pulled data starting in 2009, ALFRED (FRED's archival database) only began tracking month-by-month vintage snapshots for CPIAUCSL around 2015, and BLS only revises CPI seasonal factors once a year (every February).
    - Our extract_releases() filter automatically rejected pre-2015 rows where no true release date existed, keeping only the 114 genuine point-in-time CPI releases from 2016-2026 rather than inventing fake release dates.
- Testing Prediction #1: "Cheated" Final Data vs. True Point-in-Time (compare_cheated_vs_point_in_time()):
    - To see what happens when researchers accidentally use today's revised FRED data instead of historical snapshots, we took the final 2026 revised values (keep="last"), computed the final monthly changes (print_t_cheated), standardised them on the exact same historical release dates, and ran side-by-side Newey-West regressions against our leak-free point-in-time print_z.
    - On Retail Sales (RSAFS, t+1..t+1), using the final 2026 revised data creates a massive fake post-print signal (t = 4.95 on ZN, t = 4.01 on ZF and ZB). Once we strip out revision look-ahead bias using true historical snapshots, those t-statistics collapse into statistically insignificant noise (t = 1.70 on ZN,     t = 1.30 on ZF, t = 1.90 on ZB).
- Testing Prediction #2: Do Messy Recent Revisions Kill Bond Drift? (run_event_regressions())
    - Because extreme shocks (like COVID 2020 payroll swings or annual February CPI updates) make rev_vol_t Z-scores explode into giant outliers, we converted rev_vol_t into a bounded 0-to-1 expanding percentile rank (rev_vol_rank, shifted by 1) and included both rev_vol_rank and print_z * rev_vol_rank in the regression.
    - Across PAYEMS, CPIAUCSL, and RSAFS, the interaction term (t_inter) stays largely within [-2, +2] noise across t+1..t+5, confirming there is no tradable drift edge when government revisions are noisy.
- Testing Prediction #3: Does Trading Cost Wipe Out Any Remaining Profit? (run_cost_audit()):
    - We took our most consistent multi-day point-in-time drift signal (PAYEMS prior-month revision rev_z on ZN over t+1..t+5, t_rev = -3.26; short ZN when rev_z > 0, long ZN when rev_z < 0, across N = 188 releases) and compared Gross PnL against 1x round-trip futures costs (1.5 bps) and 2x round-trip futures costs (3.0 bps).
    - Even before costs, the gross edge is microscopic -- just 0.37 bps per trade (+0.04% cumulative return over 16 years, 0.015 annualised Sharpe, 48.4% win rate). Subtracting realistic 1x trading costs (1.5 bps) immediately turns the strategy negative (-1.13 bps per trade) and 2x trading costs (3.0 bps) pushes cumulative PnL deeply underwater.
