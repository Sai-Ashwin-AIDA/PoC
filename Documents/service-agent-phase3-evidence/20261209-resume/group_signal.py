"""One approved graceful original-console interrupt; never a retry loop."""
import ctypes
from ctypes import wintypes
import datetime as dt
import json
import os
import time
from record import HERE,write

approval=json.loads((HERE/'maintenance-approval.json').read_bytes())
assert approval['approved'] and approval['scope']=='one-existing-development-group-stop-restart'
assert not (HERE/'group-stop-intent.json').exists(),'Signal already attempted; observe, never replay'
group=json.loads((HERE/'group-inventory.log').read_bytes())
kernel=ctypes.WinDLL('kernel32',use_last_error=True)
kernel.FreeConsole()
assert kernel.AttachConsole(23236)
HANDLER=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.DWORD)
handler=HANDLER(lambda event:True)
assert kernel.SetConsoleCtrlHandler(handler,True)
values=(wintypes.DWORD*128)()
count=kernel.GetConsoleProcessList(values,128)
assert 0<count<=128
allowed={v['pid'] for v in group['tree']}|{27700,12092,9632,os.getpid()}
assert set(values[:count])<=allowed,'Unknown console participant; no signal sent'
write(HERE/'group-stop-intent.json',dict(at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),supervisor=23236,
      console_members=list(values[:count]),signal='CTRL_C',idle_verified_by_parent=True,scope=approval['scope']))
assert kernel.GenerateConsoleCtrlEvent(0,0)
time.sleep(.5)
kernel.FreeConsole()
