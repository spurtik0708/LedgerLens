from app.replay import synthetic_trades, build_ledger, ERROR_TYPES

def test_deterministic():
    a=synthetic_trades(50,seed=7); b=synthetic_trades(50,seed=7)
    assert [(t.trade_id,t.price) for t in a]==[(t.trade_id,t.price) for t in b]

def test_no_errors_when_rate_zero():
    trades=synthetic_trades(100)
    entries,errors=build_ledger(trades,error_rate=0)
    assert len(entries)==100 and errors==[]

def test_all_error_types_labelled():
    trades=synthetic_trades(2000,seed=1)
    entries,errors=build_ledger(trades,seed=1,error_rate=0.5)
    assert {e["error_type"] for e in errors}==set(ERROR_TYPES)
    assert all(e["run_id"] for e in errors)

def test_split_sums_to_original():
    trades=synthetic_trades(500,seed=3)
    entries,errors=build_ledger(trades,seed=3,error_rate=1.0)
    # every trade labelled exactly once at rate 1.0
    assert len(errors)==500
