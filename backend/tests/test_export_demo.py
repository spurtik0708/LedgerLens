import json, subprocess, sys, pathlib
def test_export_matches_engine():
    root=pathlib.Path(__file__).resolve().parents[2]
    out=root/"frontend"/"public"/"demo.json"
    subprocess.run([sys.executable,"-m","app.export_demo"],cwd=root/"backend",check=True)
    data=json.loads(out.read_text())
    from tests.test_detection import run
    from app.detection import rule_flags, ml_flags, group_flags
    t,e,err,r=run(); flags=rule_flags(t,e,r)+ml_flags(t,e)
    assert data["overview"]["open_exceptions"]==len(group_flags(flags))
    assert data["overview"]["trades"]==2000
    assert len(data["exceptions"]["items"])==len(group_flags(flags))
