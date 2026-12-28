"""adapter.py [GPU名] : Chromeの場所、GPUを指定する起動引数、GPUの名前を出す。名前がなければ専用メモリが一番多いGPUを選ぶ"""
import sys,os
from pathlib import Path
import ctypes as c,uuid
U=c.c_uint; P=c.c_void_p
class Desc(c.Structure):
 _fields_=[('desc',c.c_wchar*128),('ids',U*4),('ram',c.c_size_t*3),('lo',U),('hi',c.c_int),('flags',U)]
def fn(obj,ix,*types):
 return c.WINFUNCTYPE(c.c_long,P,*types)(c.cast(obj,c.POINTER(c.POINTER(P)))[0][ix])
f=P()
assert c.windll.dxgi.CreateDXGIFactory1(uuid.UUID("770aae78-f26f-4dba-a829-253c83d1b387").bytes_le,c.byref(f))==0
luid=None;want=sys.argv[1] if len(sys.argv)>1 else '';best=-1
for i in range(16):
 a=P()
 if fn(f,12,U,P)(f,i,c.byref(a))!=0:break
 d=Desc();assert fn(a,10,P)(a,c.byref(d))==0
 if d.flags&2:continue # CPU描画は使わない
 if want in d.desc and d.ram[0]>best:best=d.ram[0];luid=f'{d.hi},{d.lo}';name=d.desc
if not luid:raise SystemExit((want or 'GPU')+' が見つかりません')
exe=next((p for k in ('ProgramFiles','LOCALAPPDATA','ProgramFiles(x86)') if k in os.environ and (p:=Path(os.environ[k])/'Google/Chrome/Application/chrome.exe').is_file()),None)
if not exe:raise SystemExit('Chrome が見つかりません')
print(exe);print('--use-adapter-luid='+luid);print(want or name)
