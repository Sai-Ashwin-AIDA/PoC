"""Read-only original-console membership; no signal or process termination."""
import ctypes
from ctypes import wintypes
import json
import os
from record import HERE,write

group=json.loads((HERE/'group-inventory.log').read_bytes())
kernel=ctypes.WinDLL('kernel32',use_last_error=True)
kernel.FreeConsole()
attached=bool(kernel.AttachConsole(group['supervisor']))
error=ctypes.get_last_error() if not attached else None
ids=[]
if attached:
    values=(wintypes.DWORD*128)()
    count=kernel.GetConsoleProcessList(values,128)
    assert 0<count<=128
    ids=list(values[:count])
    kernel.FreeConsole()
allowed={r['pid'] for r in group['tree']}|{27700,12092,9632,os.getpid()}
result=dict(attached=attached,error_code=error,console_process_ids=ids,probe_pid=os.getpid(),
            expected_only=attached and set(ids)<=allowed,unexpected_process_ids=sorted(set(ids)-allowed),
            signals_sent=0,processes_stopped=0)
write(HERE/'original-console-review.json',result)
print(json.dumps(result))
