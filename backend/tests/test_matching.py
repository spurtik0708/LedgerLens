from datetime import timedelta
from app.replay import synthetic_trades, build_ledger
from app.matching import reconcile

def test_clean_all_exact():
    trades=synthetic_trades(100)
    entries,_=build_ledger(trades,error_rate=0)
    r=reconcile(trades,entries)
    assert len(r.matches)==100 and all(m.stage=="exact" for m in r.matches)
    assert not r.unmatched_trades and not r.unmatched_entries

def test_errors_leave_unmatched():
    trades=synthetic_trades(500,seed=5)
    entries,errors=build_ledger(trades,seed=5,error_rate=0.3)
    r=reconcile(trades,entries)
    assert len(r.matches)<500
    stages={m.stage for m in r.matches}
    assert "many_to_one" in stages  # split entries recovered

def test_grace_window_pending_not_exception():
    trades=synthetic_trades(10)
    entries,_=build_ledger(trades,error_rate=1.0,seed=9)
    # force missing: empty ledger, now inside grace
    r=reconcile(trades,[],now=trades[0].trade_time+timedelta(seconds=10))
    assert trades[0].trade_id in r.pending_trades
    r2=reconcile(trades,[],now=trades[-1].trade_time+timedelta(hours=1))
    assert len(r2.unmatched_trades)==10
