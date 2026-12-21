# 07 — Time Alignment, Calendars & Time Zones

## Rules
- Store timestamps in UTC with nanosecond precision where needed. Keep the exchange local time and the **exchange calendar** for sessions.
- Use exchange calendars (e.g., `exchange_calendars` / `pandas_market_calendars`) for holidays, half-days, and session times. Don't hard-code weekday logic.
- DST: US and EU change on different dates, so cross-market offsets shift for a few weeks each year.

## Asynchronous closes
- Asian, European, and US closes happen at different times. A same-date join of close prices mixes information sets: Tokyo's close precedes news that New York's close reflects.
- For correlations/betas across time zones: use multi-day returns, lead/lag adjustments, or synchronized snapshots (e.g., all markets at a fixed UTC time).
- **Epps effect:** correlations computed from high-frequency asynchronous data are biased toward zero. Use refresh-time sampling or appropriate estimators.

## As-of joins
```python
pd.merge_asof(signals.sort_values("decision_ts"),
              fundamentals.sort_values("knowledge_ts"),
              left_on="decision_ts", right_on="knowledge_ts",
              by="permno", direction="backward",
              tolerance=pd.Timedelta(days=550))   # max staleness
```

## Execution realism
Signals computed at the close can't trade at that same close unless modeled (MOC orders). Use next-open or VWAP fills and include costs. A cleaning shortcut (filling the decision-time price with the close) often leaks.
