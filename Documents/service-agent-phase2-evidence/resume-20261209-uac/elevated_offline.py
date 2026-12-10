"""UAC scope: only native filesystem pytest, then whole Service offline pytest.

No install, machine configuration, live pack, other process control or onboarding.
Run with the absolute Service venv executable. Fresh basetemps/proofs are owned.
"""
from record import *
import ctypes


def main():
    status=HERE/'elevated-owner.json'
    assert not status.exists()
    owner=dict(pid=os.getpid(),state='running',start_utc=dt.datetime.now(dt.timezone.utc).isoformat(),elevated=bool(ctypes.windll.shell32.IsUserAnAdmin()),outcomes=[])
    status.write_text(json.dumps(owner,indent=2)+'\n',encoding='utf-8')
    try:
        assert owner['elevated'],'UAC helper did not receive an elevated token'
        for name,tests in [('native-elevated',['tests/test_five_tool_filesystem.py']),('full-elevated',[])]:
            base=HERE/(name+'-temp'); junit=HERE/(name+'.xml')
            assert not base.exists() and not junit.exists()
            outcome=run(name,[PYTHON,'-m','pytest',*tests,'-ra','--basetemp='+str(base),'--junitxml='+str(junit)],APP,'native-Windows-elevated-offline')
            owner['outcomes'].append(outcome)
            c=outcome['counts'] or {}
            if outcome['exit'] or any(c.get(k,1) for k in ['failed','errors','skipped']):break
    except Exception:
        owner['helper_error']='Offline helper failed; inspect owned command evidence. No retry.'
        raise
    finally:
        owner.update(state='settled',finished_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        status.write_text(json.dumps(owner,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
