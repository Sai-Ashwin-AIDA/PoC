"""Narrow elevated pytest helper: read-only verification of two owned report files."""
from record import *
import ctypes


def main():
    status=HERE/'retained-owner.json'; assert not status.exists()
    owner=dict(pid=os.getpid(),state='running',elevated=bool(ctypes.windll.shell32.IsUserAnAdmin()),start_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    status.write_text(json.dumps(owner,indent=2)+'\n',encoding='utf-8')
    try:
        assert owner['elevated']
        outcome=run('retained-reports-elevated',[PYTHON,'-m','pytest',HERE/'test_retained_reports.py','-ra',
            '--basetemp='+str(HERE/'retained-reports-temp'),'--junitxml='+str(HERE/'retained-reports-elevated.xml')],APP,'native-Windows-elevated-offline-read-only')
        owner['outcome']=outcome
    finally:
        owner.update(state='settled',finished_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        status.write_text(json.dumps(owner,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
