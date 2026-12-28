"""reading.json を読む。画素は frames.npy（正面=0、本人の左=48、後ろ=96、右=144）の 横,縦"""
import json
from base import R
_=json.load(open(R+'reading.json',encoding='utf8'))
SHEET={n:(s['frame'],s['a'],s['b'],s.get('sink',0)) for n,s in _['sheets'].items()}
TIP={n:tuple(s['tip']) for n,s in _['sheets'].items()}
CAP={n for n,s in _['sheets'].items() if s.get('cap')} # 頭頂を横切る束。付け根を広げない
SCALP=_.get('scalp') or {'type':'none'}
TUBES=_.get('tubes');TRUNK=TUBES['trunk'] if TUBES else [];TAIL={n:(tuple(s['at']),tuple(s['size']),s['tip']) for n,s in TUBES['strands'].items()} if TUBES else {};FREE=(TUBES.get('free') or {}) if TUBES else {}
