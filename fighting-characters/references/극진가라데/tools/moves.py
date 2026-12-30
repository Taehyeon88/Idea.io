"""극진 가라데 기술별 키포즈. 실행하면 images/ 폴더에 연속 컷과 GIF를 다시 만든다.

    python moves.py            전체
    python moves.py seiken     하나만
    python moves.py sheets     서기, 한눈에 보기, 위에서 본 그림만

자세는 레퍼런스 문서에 적은 영상을 보고 손으로 옮긴 해석이다.
x,y=골반  t=몸통  h=고개  u/f=위팔/아래팔  t?/s?=허벅지/정강이  a=앞쪽 팔다리  b=뒤쪽  p?=발을 딛는 x
"""
import os
import sys
from figure import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'images')
LIE = dict(t=180, h=178, ua=150, fa=165, ub=205, fb=185, ta=42, sa=-42, tb=22, sb=-30, y=None)
FLAT = {**LIE, 'ta': 20, 'sa': -10, 'tb': 5, 'sb': -10}
ROLLED = {**LIE, 't': -180, 'h': -182, 'ta': -318, 'sa': -402, 'tb': -338, 'sb': -390,
          'ua': -210, 'fa': -195, 'ub': -155, 'fb': -175}
ZAN = dict(y=68, t=84, h=74, ua=-24, fa=-14, ub=-160, fb=-15, sideb=-1)
HUG = dict(ua=-75, fa=-170, ub=-60, fb=-160)
KNEEL = dict(t=48, h=20, ta=-88, sa=-172, tb=-100, sb=-178, y=None, **HUG)
CURL = dict(t=4, h=-25, ta=-62, sa=-178, tb=-70, sb=-180, y=None, ua=-60, fa=-150, ub=-50, fb=-140)
GUARD = dict(ua=-52, fa=62, ub=-78, fb=66)
STAND = dict(x=0, y=93, t=87, h=88, pa=30, pb=-30, ik={}, **GUARD)
M = []


def mv(*a, **k):
    M.append(Move(*a, **k))


def d(x=100, **k):
    return dict(x=x, pa=x - 28, pb=x + 30, **k)


mv('seiken', '정권 지르기: 땅에서 온 힘을 한 점에 박는다', [
    dict(A={}, D=d(108), cap=('준비', '표정 없이 선다'), hold=8),
    dict(A=dict(x=-12, y=85, t=86, ub=-168, fb=-25, ua=-22, fa=10, pa=34, pb=-36), d=10, hold=9,
         cap=('장전', '골반을 감고\n뒷주먹을 허리에 둔다')),
    dict(A=dict(x=16, y=79, t=80, ik=dict(hb=('D.belly', -1)), ua=-150, fa=-30, pa=50, pb=-54), D=dict(t=78, h=55),
         d=3, e='in', trail='A.hb', hit='A.hb', stop=9, cap=('타격', '뒷발부터 주먹까지\n한 직선으로 박힌다')),
    dict(D=dict(x=114, y=76, t=56, h=25, **HUG), d=9, hold=16, cap=('여운', '날아가지 않는다\n주먹 위로 접힌다')),
])

mv('shitatsuki', '시타쓰키: 허리가 감기고, 되돌아오며 간을 판다', [
    dict(A=dict(x=16, pa=44, pb=-14), D=d(88), cap=('밀착', '가슴이 닿을 거리'), hold=6),
    dict(A=dict(x=12, y=82, t=78, ub=-128, fb=-62, ua=-48, fa=72), d=8, hold=6, cap=('비틀기', '한쪽으로 감는다\n겨드랑이는 닫는다')),
    dict(A=dict(x=24, y=91, t=88, ik=dict(hb=('D.belly', -1))), D=dict(t=92, h=70, y=96), d=3, e='in', trail='A.hb',
         hit='A.hb', stop=6, power=.8, cap=('타격 1', '아래에서 위로')),
    dict(A=dict(x=20, y=84, t=94, ik={}, ub=-70, fb=70, ua=-120, fa=-50), D=dict(t=80, h=45, y=88), d=5, hold=2,
         cap=('되감기', '친 힘이 그대로\n반대쪽 장전이 된다')),
    dict(A=dict(x=28, y=92, t=84, ik=dict(ha=('D.belly', -1))), D=dict(t=62, h=30, y=84, x=92), d=3, e='in',
         trail='A.ha', hit='A.ha', stop=10, power=1.1, cap=('타격 2', '간으로 45도')),
    dict(A=dict(ik={}, ua=-52, fa=62), D=dict(x=94, **KNEEL), d=12, hold=14, lab='여운'),
])

mv('gedan', '하단차기: 채찍이 아니라 도끼', [
    dict(A=dict(x=0), D=d(106), cap=('준비', '45도로 작게 비켜 선다'), hold=6),
    dict(A=dict(x=12, y=95, t=98, pa=36, tb=-28, sb=-118, ub=-40, fb=60, ua=-40, fa=70), d=7, hold=3,
         cap=('들기', '무릎을 먼저 높이 든다')),
    dict(A=dict(x=22, y=92, t=104, ik=dict(fb=((88, 62), 1)), ub=-140, fb=-120), D=dict(y=88), d=3, e='in',
         trail='A.fb', hit=(86, 64), stop=9, cap=('타격', '정강이로 허벅지를\n비스듬히 내려찍는다')),
    dict(A=STAND, D=dict(x=110, y=82, t=70, h=62, pa=92, pb=136), d=8, hold=5,
         cap=('한 박자 뒤', '다리가 먼저 꺾이고\n상체가 늦게 기운다')),
    dict(D=dict(x=122, y=94, t=74, h=50, ta=-48, sa=-150, pb=126, ua=-70, fa=-60), d=9, hold=14,
         cap=('누적', '한 발로 버티며 선다')),
])

mv('hiza', '무릎차기: 아래에서 뚫어 올린다', [
    dict(A=dict(x=-20, pa=8, pb=-50), D=d(92), cap=('거리', '뛰어들 자리를 본다'), hold=6),
    dict(A=dict(x=16, y=90, t=80, pa=34, pb=-30, ik=dict(ha=('D.sh', -1))), d=6, hold=3, cap=('진입', '앞손으로 어깨를 누른다')),
    dict(A=dict(x=34, y=108, t=104, h=80, pa=38, tb=8, sb=-112, ub=-150, fb=-120, ik={}, ua=-52, fa=62),
         D=dict(x=104, y=100, t=52, h=15, pa=74, pb=112, **HUG), d=3, e='in', trail='A.kb', hit='A.kb', power=1.15, stop=11,
         cap=('타격', '무릎 위에 걸려\n잠깐 뜬다')),
    dict(A={**STAND, 'x': 12, 'pa': 40, 'pb': -18}, D=dict(x=100, **KNEEL), d=10, hold=14, cap=('여운', '미끄러져 내려온다')),
])

mv('maegeri', '앞차기: 밀지 말고 말뚝처럼 꽂는다', [
    dict(A=dict(x=-8, pa=22, pb=-40), D=d(118), cap=('준비', '다가오는 상대를 본다'), hold=6),
    dict(A=dict(x=0, y=98, t=88, pa=8, tb=42, sb=-98), D=dict(x=112), d=6, hold=4, cap=('들기', '무릎이 가슴까지')),
    dict(A=dict(x=12, y=98, t=108, h=92, ik=dict(fb=('D.belly', 1)), ub=-110, fb=20), D=dict(t=72, h=50), d=3, e='in',
         trail='A.fb', hit='A.fb', stop=9, cap=('타격', '골반을 밀어 찌른다')),
    dict(A=dict(x=0, y=98, t=90, tb=40, sb=-100, ik={}, ub=-78, fb=66), D=dict(x=128, y=80, t=54, h=30, pb=164, **HUG),
         d=4, hold=2, cap=('회수', '잡히기 전에\n바로 접는다')),
    dict(A=STAND, d=6, hold=12, lab='여운'),
])

mv('jodan', '붙은 거리의 상단차기: 보이지 않는 곳에서 올라온다', [
    dict(A=dict(x=14, pa=42, pb=-16), D=d(84), cap=('밀착', '발을 볼 공간이 없다'), hold=8),
    dict(A=dict(x=2, y=100, t=116, h=100, pa=6, tb=52, sb=-70), D=dict(ua=-85, fa=0, ub=-95, fb=0), d=6, hold=1,
         cap=('눕기', '상체를 눕혀\n발이 지날 길을 만든다')),
    dict(A=dict(x=0, y=102, t=142, h=118, ik=dict(fb=('D.head', 1)), ua=-20, fa=20, ub=-150, fb=-120), D=dict(t=94, h=112),
         d=3, e='in', trail='A.fb', hit='D.head', layer='under', stop=10, power=1.1, cap=('타격', '손은 내려간 채로 맞는다')),
    dict(A=STAND, D=dict(t=92, h=100, ua=-95, fa=-85, ub=-95, fb=-88), d=7, hold=10, cap=('정지', '잠깐 그대로 서 있다')),
    dict(D=dict(x=104, y=52, t=116, h=140, pa=76, pb=122, ua=-120, fa=-100, ub=-130, fb=-110), d=8, e='in',
         cap=('붕괴', '축이 풀린다')),
    dict(D=dict(x=112, **FLAT), d=5, e='in', hold=18, cap=('여운', '손으로 짚지 못한다')),
], view=(-105, 230))

mv('brazilian', '브라질리언 킥: 앞차기인 줄 알았는데 위에서 떨어진다', [
    dict(A=dict(x=-4), D=d(98), cap=('준비', '평소와 같다'), hold=5),
    dict(A=dict(x=4, y=99, t=96, pa=10, tb=34, sb=-95), D=dict(ua=-80, fa=-25, ub=-85, fb=-20, h=62), d=6, hold=4,
         cap=('속임', '앞차기와 똑같은 무릎\n상대 손이 내려간다')),
    dict(A=dict(x=2, y=102, t=128, h=104, tb=76, sb=62, ua=-30, fa=10, ub=-140, fb=-100), d=4, trail='A.fb',
         cap=('뒤집기', '골반을 뒤집어\n발이 머리 위로 넘어간다')),
    dict(A=dict(x=6, y=102, t=138, h=112, ik=dict(fb=('D.head', 1))), D=dict(t=86, h=50), d=3, e='in', trail='A.fb',
         hit='D.head', layer='under', power=1.15, stop=10, cap=('타격', '비스듬히 내려찍는다')),
    dict(A=STAND, D=dict(x=102, **CURL), d=11, e='in', hold=16, cap=('여운', '위에서 눌려 주저앉는다')),
], h=320)

mv('domawashi', '몸통 회전차기: 몸을 통째로 던진다', [
    dict(A=dict(x=-30, pa=0, pb=-60), D=d(96), cap=('준비', '한 번뿐이다'), hold=8),
    dict(A=dict(x=0, y=84, t=8, h=-10, pa=14, tb=-185, sb=-170, ua=-60, fa=-60, ub=-70, fb=-80), d=6, trail='A.fb',
         cap=('던지기', '머리가 먼저 떨어진다')),
    dict(A=dict(x=34, y=100, t=-72, h=-50, ta=-215, sa=-262, tb=-255, sb=-245, ua=-20, fa=-62, ub=-165, fb=-118), d=4,
         e='lin', trail='A.fb', cap=('거꾸로', '몸이 바퀴가 된다')),
    dict(A=dict(x=46, y=86, t=-128, h=-100, ta=-262, sa=-330, ua=-150, fa=-185, ub=-30, fb=-20, ik=dict(fb=('D.head', 1))), D=dict(t=82, h=55), d=3, e='lin',
         trail='A.fb', hit='D.head', layer='under', power=1.3, stop=12, cap=('타격', '뒤꿈치가 위에서\n떨어진다')),
    dict(A=dict(x=-2, t=-186, h=-190, ta=-322, sa=-395, tb=-335, sb=-385, ua=-210, fa=-200, ub=-160, fb=-170, y=None, ik={}),
         D=dict(x=150, **FLAT), d=8, e='in', hold=16, cap=('여운', '둘 다 바닥에 있다\n빗나갔다면 나만 누워 있다')),
], view=(-125, 215), h=320)

mv('ashikake', '다리 걸어 뒤로 넘기기: 위는 밀고 아래는 쓸어 낸다', [
    dict(A=dict(x=-6), D=d(92), cap=('거리', '앞손이 먼저 나간다'), hold=6),
    dict(A=dict(x=32, y=90, t=84, pa=58, pb=-6, ik=dict(ha=('D.sh', -1))), D=dict(t=92), d=5, hold=3,
         cap=('진입', '상대 앞발 바깥에 선다')),
    dict(A=dict(x=40, y=90, t=92, pa=52, ik=dict(ha=('D.sh', -1), fb=((86, 26), 1)), ub=-150, fb=-60),
         D=dict(x=98, y=84, t=122, h=110, ta=-52, sa=-40, pb=118, ua=-20, fa=60, ub=0, fb=70), d=4, e='in',
         trail='A.fb', cap=('걸기', '위와 아래가\n반대로 움직인다'),
         arrows=[((92, 196), (150, 178), -.15), ((112, 20), (54, 12), -.15)]),
    dict(A=dict(x=36, y=84, t=80, pa=62, pb=0, ik={}, ua=-30, fa=-30),
         D=dict(x=112, y=44, t=158, h=150, ta=22, sa=10, tb=5, sb=-10, ua=40, fa=70, ub=60, fb=90), d=3, e='lin', hold=1,
         cap=('빈 순간', '발이 사라졌다')),
    dict(A=dict(x=34, pa=80, pb=-14, **ZAN), D=dict(x=118, **LIE), d=4, e='in', hit=(150, 10), power=.8, stop=5, hold=26,
         cap=('제압', '낮게 따라가 겨눈다')),
], view=(-70, 235))

mv('kickcatch', '킥 캐치: 막는 손이 곧 공격하는 손', [
    dict(A=dict(x=0), D=d(118), cap=('유인', '앞차기를 기다린다'), hold=6),
    dict(A=dict(x=-4, y=88, t=80, h=70, ik=dict(hb=('D.fb', -1))),
         D=dict(x=108, y=99, t=104, pa=100, ik=dict(fb=((34, 90), 1))), d=5, hold=3, cap=('걷기', '손으로 아래에서\n걷어 낸다')),
    dict(A=dict(x=32, y=92, t=84, pa=62, pb=-4, ik=dict(hb=('D.fb', -1), ha=('D.sh', 1))),
         D=dict(x=108, y=99, t=112, h=100, pa=102, ik=dict(fb=((50, 138), 1)), ua=-20, fa=60, ub=20, fb=60), d=6, hold=3,
         cap=('파고들기', '그 손으로 들고\n반대 팔로 가슴을 누른다'),
         arrows=[((14, 96), (18, 166), .1), ((116, 204), (166, 176), -.2)]),
    dict(A=dict(x=48, y=84, t=70, pa=78, pb=8, ik=dict(hb=('D.fb', -1), ha=('D.sh', 1))),
         D=dict(x=112, y=52, t=158, h=148, ta=-10, sa=20, ik=dict(fb=((72, 130), 1)), ua=40, fa=70, ub=60, fb=80), d=4, e='in',
         cap=('뒤집기', '다리는 위로\n등은 아래로')),
    dict(A=dict(x=52, pa=92, pb=2, ik={}, **ZAN), D=dict(x=120, ik={}, **LIE), d=4, e='in', hit=(156, 10), power=.8, stop=5,
         hold=24, cap=('제압', '등부터 떨어진다')),
], view=(-65, 238))

FLIP_A = dict(x=66, y=96, t=16, h=0, pa=62, tb=-196, sb=-190, ik=dict(ha=('D.sh', 1)), ub=-60, fb=-70)
FLIP_D = dict(x=62, y=112, t=-52, h=-60, ta=-214, sa=-196, tb=-198, sb=-215, ua=-60, fa=-40, ub=-80, fb=-60)
AIR_A = dict(x=70, y=88, t=50, h=30, tb=-150, sb=-165, ik={}, ua=-60, fa=-50, ub=-60, fb=-60)
AIR_D = dict(x=-6, y=52, t=-128, h=-120, ta=-265, sa=-290, tb=-245, sb=-280, ua=-120, fa=-100, ub=-140, fb=-120)
TURN_A = dict(face=-1, x=88, y=82, t=72, h=60, pa=72, pb=98, ik=dict(ha=('D.neck', 1)), ub=-50, fb=20, nocoat=1)
TURN_D = dict(x=102, y=84, t=34, h=10, pa=66, pb=136, ua=-70, fa=0, ub=-60, fb=0)
BAIT_A = dict(x=2, y=86, t=80, pa=34, pb=-34, ik=dict(hb=('D.chest', -1)))

mv('maetaoshi', '앞쪽으로 넘기기: 버티려는 힘으로 넘어간다', [
    dict(A=BAIT_A, D=d(84, t=66, h=70, y=86), hit='A.hb', power=.6, cap=('미끼', '때려서 상대가\n앞으로 버티게 한다'), hold=8,
         arrows=[((124, 206), (78, 200), .2, '', '#8A7B6C')]),
    dict(A=dict(x=34, y=86, t=82, pa=14, pb=84, ik=dict(ha=('D.sh', -1)), ub=-78, fb=66), D=dict(x=98, t=66), d=5, hold=3,
         cap=('진입', '물러서지 않고 같이 들어가\n오른발을 두 발 사이에')),
    dict(A=TURN_A, D=TURN_D, d=5, hold=4, cap=('정렬', '등을 돌려 발을 맞추고\n등 위를 누른다')),
    dict(A=FLIP_A, D=FLIP_D, d=4, e='in', trail='A.fb', hold=2, cap=('폭발', '다리를 뒤로 차올린다'),
         arrows=[((128, 40), (160, 104), .25), ((-14, 128), (-30, 62), .2)]),
    dict(A=AIR_A, D=AIR_D, d=3, e='lin', lab='빈 순간'),
    dict(A=dict(x=82, pa=44, pb=130, **ZAN), D=dict(x=-26, **ROLLED), d=4, e='in', hit=(8, 10), power=.9, stop=6, hold=28,
         cap=('잔심', '진 쪽은 구르고\n이긴 쪽은 멈춘다')),
], view=(-115, 202))

mv('wall', '전진하는 벽: 때린 쪽이 물러난다', [
    dict(A=dict(x=4), D=d(112), cap=('도발', '막지 않고 기다린다'), hold=6),
    dict(D=dict(x=92, y=84, t=78, pa=60, pb=138, ik=dict(hb=('A.belly', -1))), d=4, e='in', trail='D.hb', hit='D.hb', layer='over',
         power=.7, stop=7, hold=4, cap=('맞음', '발도, 눈도\n움직이지 않는다')),
    dict(A=dict(x=26, y=90, pa=58, pb=-4), D=dict(x=122, y=92, t=98, h=84, pa=96, pb=150, ik={}, **GUARD), d=10, hold=6,
         cap=('한 걸음', '맞은 쪽이 앞으로 온다')),
    dict(A=dict(x=50, pa=82, pb=20), D=dict(x=146, t=102, pa=120, pb=176), d=10, hold=12, cap=('압박', '벽이 다가온다')),
], view=(-60, 205))

mv('sune', '정강이 막기: 단련된 몸이 방패다', [
    dict(A={}, D=d(108), cap=('대기', '중심은 가운데'), hold=5),
    dict(D=dict(x=96, y=95, t=98, pa=82, tb=-28, sb=-118), A=dict(x=-4, y=98), d=6, cap=('예고', '상대 무릎이 올라온다')),
    dict(A=dict(x=-6, y=100, t=92, ta=2, sa=-82, pb=-10), D=dict(x=90, y=92, t=104, ik=dict(fb=((40, 66), 1))), d=3, e='in',
         trail='D.fb', hit=(44, 68), power=.8, stop=8, hold=3, cap=('받기', '뼈로 뼈를 받는다')),
    dict(A=dict(x=16, y=90, pa=52, pb=-14), D=dict(x=112, y=90, t=84, h=60, ik={}, pa=88, pb=140), d=7, hold=12,
         cap=('되돌려 주기', '내린 발이 곧 전진이다')),
])

HIT = dict(A=dict(x=10, y=84, pa=44, pb=-34, ik=dict(hb=('D.belly', -1))), D=d(92, t=80, h=60), hit='A.hb')
mv('fall_body', '몸통을 맞고 무너짐: 접힌다', [
    dict(HIT, cap=('순간', '숨이 멎는다'), stop=8, hold=4),
    dict(A=STAND, D=dict(x=96, y=80, t=58, h=30, **HUG), d=9, hold=5, cap=('접힘', '두 팔이 배로 모인다')),
    dict(D=dict(x=100, **KNEEL), d=9, e='in', hold=5, cap=('무릎', '때린 사람 쪽으로\n무너진다')),
    dict(D=dict(x=108, **CURL), d=10, hold=16, cap=('웅크림', '이마가 바닥에 닿는다')),
])

mv('fall_wrong', '피해야 할 예: 멀리 날아가는 넉백', [
    dict(HIT, cap=('순간', '같은 주먹인데'), stop=5, hold=1),
    dict(D=dict(x=170, y=100, t=130, h=130, ta=-20, sa=-10, tb=0, sb=10, ua=20, fa=30, ub=30, fb=40), d=6, e='out',
         cap=('날아감', '무게가 아니라\n바람이 된다')),
    dict(D=dict(x=230, **LIE), d=6, e='in', hold=14, cap=('착지', '접근전의 압박이\n사라진다')),
], view=(-60, 300), h=220)

mv('combo', '아래로 모아 위로 끝낸다', [
    dict(A=dict(x=0), D=d(102), hold=6),
    dict(A=dict(x=-8, y=86, ub=-160, fb=-20), d=6, hold=3),
    dict(A=dict(x=18, y=82, t=80, ik=dict(hb=('D.chest', -1)), pa=48, pb=-40), D=dict(t=82, h=70), d=3, e='in', trail='A.hb',
         hit='A.hb', power=.75, stop=5, cap=('정권', '가슴에 박는다')),
    dict(A=dict(x=24, y=80, t=92, ik={}, ub=-78, fb=66, ua=-125, fa=-55), D=dict(ua=-75, fa=20, ub=-85, fb=20), d=5, hold=1),
    dict(A=dict(x=30, y=90, t=84, ik=dict(ha=('D.belly', -1)), pa=50, pb=-10),
         D=dict(t=70, h=50, ua=-85, fa=-20, ub=-95, fb=-20), d=3, e='in', trail='A.ha', hit='A.ha', power=.8, stop=6,
         cap=('시타쓰키', '팔이 배로 내려온다')),
    dict(A=dict(x=14, y=95, t=98, pa=34, tb=-28, sb=-118, ik={}, ua=-40, fa=70), d=5, hold=1),
    dict(A=dict(x=22, y=92, t=104, ik=dict(fb=((84, 62), 1)), ub=-140, fb=-120), D=dict(y=84, t=68, h=40), d=3, e='in',
         trail='A.fb', hit=(82, 64), power=.85, stop=6, cap=('하단차기', '시선이 다리로 간다')),
    dict(A=STAND, D=dict(h=30), d=6, hold=4),
    dict(A=dict(x=4, y=100, t=118, h=100, pa=8, tb=52, sb=-70), D=dict(x=98, y=90, t=80, h=52, pa=70, pb=128), d=5),
    dict(A=dict(x=8, y=102, t=140, h=116, ik=dict(fb=('D.head', 1)), ua=-20, fa=20, ub=-150, fb=-120), D=dict(t=92, h=112),
         d=3, e='in', trail='A.fb', hit='D.head', layer='under', power=1.25, stop=13, cap=('상단차기', '비어 있는 머리')),
    dict(A=STAND, D=dict(t=94, h=102, ua=-95, fa=-85, ub=-95, fb=-88), d=7, hold=9),
    dict(D=dict(x=112, y=52, t=116, h=140, pa=86, pb=132, ua=-120, fa=-100, ub=-130, fb=-110), d=8, e='in'),
    dict(A=dict(pa=48, pb=-46, **ZAN), D=dict(x=118, **FLAT), d=5, e='in', hold=26, cap=('잔심', '끝나도 풀지 않는다')),
], view=(-105, 230))

mv('rei_ougi', '토라미 레이 오의 (제안): 끌어안고, 넘기고, 멈춘다', [
    dict(A=dict(BAIT_A, sway=10), D=d(84, t=66, h=70, y=86), hit='A.hb', power=.7, cap=('난타', '상대가 앞으로\n버티게 만든다'), hold=6),
    dict(A=dict(x=24, y=86, t=78, h=66, pa=50, pb=-14, nocoat=1, ik=dict(ha=((84, 142), -1), hb=((88, 122), -1))),
         D=dict(x=70, y=88, t=84, h=70, ua=-95, fa=-70, ub=-95, fb=-80), d=5, hold=14, cloth=(-34, 40, .9),
         cap=('끌어안기', '소리가 끊긴다\n코트가 어깨에서 떨어진다')),
    dict(A=TURN_A, D=TURN_D, d=5, hold=2, cloth=(-34, 20, 1.2), lab='끌어안기'),
    dict(A=FLIP_A, D=FLIP_D, d=4, e='in', trail='A.fb', hold=2, cloth=(-34, 10, 1.6), cap=('넘기기', '버티던 힘에\n스스로 넘어간다')),
    dict(A=AIR_A, D=AIR_D, d=3, e='lin', cloth=(-34, 6, 1.9), lab='넘기기'),
    dict(A=dict(x=100, y=72, t=80, h=50, pa=74, pb=146, ua=-190, fa=-40, ub=-40, fb=-10, sideb=-1), D=dict(x=-26, **ROLLED), d=4, e='in',
         hit=(8, 10), power=.9, stop=5, hold=5, cloth=(-34, 4, 2.1), lab='넘기기'),
    dict(A=dict(x=108, y=62, t=60, h=32, ik=dict(ha=((50, 47), -1)), ub=-160, fb=-30), d=3, e='in',
         trail='A.ha', hold=34, cloth=(-34, 3, 2.3), cap=('멈춤', '때릴 수 있는데 멈춘다\n산호색 안감 위에 상대가 있다')),
], view=(-125, 205), coat=True)

STANCES = Move('stances', '서기: 힘을 보내는 순간의 모양', [
    dict(A={}, D=None, cap=('겨루기', '상체를 세우고\n손을 높이 든다')),
    dict(A=dict(x=2, y=74, pa=52, pb=-66, ub=0, fb=0, ua=-155, fa=-25, t=86), cap=('전굴', '앞으로 싣는다\n정권의 끝 그림')),
    dict(A=dict(x=0, y=97, pa=14, pb=-12, ua=-68, fa=48, ub=-62, fb=52, t=90), cap=('삼전', '안으로 조여 뿌리내린다\n방어, 기 모으기')),
    dict(A=dict(x=-24, y=80, pa=46, pb=-36, ua=-40, fa=50, ub=-95, fb=10, t=90), cap=('후굴', '뒷다리에 싣는다\n반격 준비')),
    dict(A=dict(x=-10, y=80, pa=24, la=13, fta=-55, pb=-20, ua=-45, fa=40, ub=-95, fb=15, t=90), cap=('고양이', '앞발이 비어 있다\n찰 듯 말 듯')),
    dict(A=dict(x=0, y=62, pa=52, pb=-52, sideb=-1, ua=-12, fa=0, ub=-160, fb=-15, t=90, ftb=180), cap=('기마', '넓고 낮게\n잔심의 뼈대')),
], view=(-100, 100))


def index():
    """기술마다 한 장면을 모아 한눈에 보는 표."""
    pick = [('seiken', 2, '정권'), ('shitatsuki', 4, '시타쓰키'), ('gedan', 2, '하단차기'), ('hiza', 2, '무릎차기'),
            ('maegeri', 2, '앞차기'), ('jodan', 2, '상단차기'), ('brazilian', 3, '브라질리언 킥'), ('domawashi', 3, '회전차기'),
            ('ashikake', 2, '다리 걸기'), ('kickcatch', 2, '킥 캐치'), ('maetaoshi', 3, '앞으로 넘기기'), ('ashikake', 4, '잔심')]
    by = {m.name: m for m in M}
    w, h = 290, 250
    S = Image.new('RGB', (w * 4 + 12, (h + 4) * 3 - 4), '#FFFFFF')
    for n, (nm, i, t) in enumerate(pick):
        m = by[nm]; k = m.keys[i]
        cv = Canvas(w, h, m.view); cv.floor()
        if k.get('trail'): cv.trail(m.trailpts(i, k['trail']))
        m.draw(cv, m.figs[i], hit=(m.pt(i, k['hit']), k.get('power', 1)) if k.get('hit') and nm != 'ashikake' else None,
               layer=k.get('layer', 'mid'))
        cv.text((10, 8), t, 16, NAVY, True)
        S.paste(cv.out(), (n % 4 * (w + 4), n // 4 * (h + 4)))
    S.save(os.path.join(OUT, 'index.png'), optimize=True)


def foot(cv, x, y, a, col, t=''):
    """위에서 본 발 하나."""
    p = (x, y)
    cv.cap(pol(p, a + 180, 11), pol(p, a, 11), 6, 8.5, '#FFFFFF', 2)
    cv.cap(pol(p, a + 180, 11), pol(p, a, 11), 6, 8.5, col)
    if t: cv.d.text(cv.P(p), t, font=font(13 * SS, True), fill='#FFFFFF', anchor='mm')


def top():
    W, H, G, GRAY, PALE = 400, 400, '#B7A892', '#8A7B6C', '#8E90AE'
    T = []

    def new(title):
        c = Canvas(W, H, (-100, 100)); c.base = c.H - 40 * SS
        T.append((title, c)); return c

    c = new('바깥 걸기: 미는 방향')
    for i in range(22): c.cap((-5 + 4.5 * i, 60 + 5.8 * i), (-3.4 + 4.5 * i, 62 + 5.8 * i), 1.1, 1.1, GRAY)
    foot(c, -5, 60, 250, G); foot(c, 40, 118, 250, G)
    foot(c, -48, 34, 65, NAVY); foot(c, -30, 78, 20, NAVY)
    c.arrow((54, 137), (84, 175), w=6); c.arrow((-52, 100), (-52, 138), col='#B9B2A6', w=5)
    c.text((286, 34), '여기로 민다', 15, CORAL, True, 'ra'); c.text((28, 22), '정면으로 밀면\n뒷발로 버틴다', 14, GRAY)
    c.text((12, 370), '두 뒤꿈치를 이은 선의 연장에는 발이 없다', 14)

    c = new('앞쪽 넘기기: 발의 순서')
    foot(c, -30, 142, 270, G); foot(c, 34, 160, 270, G)
    foot(c, -34, 26, 90, PALE, '왼'); foot(c, 28, 14, 75, PALE, '오')
    c.arrow((26, 34), (12, 86), bend=.12); foot(c, 10, 106, 180, NAVY, '1')
    c.arrow((-38, 44), (-30, 84), bend=-.2); foot(c, -26, 104, 265, NAVY, '2')
    c.arrow((26, 108), (78, 70), bend=.3, w=6); c.text((282, 236), '3 뒤로 차올림', 15, CORAL, True)
    c.text((150, 20), '상대의 두 발', 14, GRAY, True); c.text((12, 370), '1 두 발 사이로   2 돌아서 나란히   3 뒤로', 14)

    c = new('사바키: 이미 옆에 있다')
    c.cap((0, 172), (0, 172), 26, 26, '#F0D9D6')
    foot(c, -9, 122, 270, G); foot(c, 12, 142, 270, G); c.arrow((0, 106), (0, 54), col=GRAY, w=6)
    foot(c, -10, 34, 90, PALE); foot(c, 12, 22, 90, PALE)
    c.arrow((28, 24), (62, 118), bend=-.38, w=6); foot(c, 58, 140, 190, NAVY); foot(c, 62, 164, 200, NAVY)
    c.arrow((40, 152), (22, 158), w=4); c.text((66, 10), '등 쪽 사각', 14, CORAL, True); c.text((120, 220), '공격선', 14, GRAY, True)
    c.text((12, 370), '물러나지 않고 바깥으로 돌아 등 옆에 선다', 14)

    S = Image.new('RGB', (W * 3 + 8, H + 38), '#FFFFFF')
    dr = ImageDraw.Draw(S); dr.rectangle((0, 0, S.width, 34), fill='#1C2542')
    for i, (t, c) in enumerate(T):
        S.paste(c.out(), (i * (W + 4), 38))
        dr.text((i * (W + 4) + 12, 6), t, font=font(16, True), fill='#FFFFFF')
    S.save(os.path.join(OUT, 'top.png'), optimize=True)


def chain():
    """땅에서 주먹까지 힘이 지나는 길."""
    f = {x.name: x for x in M}['seiken'].figs[2]['A']
    c = Canvas(760, 420, (-190, 200)); c.floor(); c.fig(f, sway=-14)
    j = f.j; pts = [j['fb'], j['hip'], j['chest'], j['hb']]
    for a, b in zip(pts, pts[1:]): c.arrow(a, b, w=5)
    lab = [('뒷발이 땅을 민다', -60, -70, 'ra'), ('골반이 먼저 돈다', -60, -20, 'ra'), ('몸통이 따라온다', -80, -50, 'ra'), ('주먹은 마지막에 나간다', 26, -12, 'la')]
    for n, (p, (t, dx, dy, an)) in enumerate(zip(pts, lab)):
        q = c.P(p); r = 12 * SS
        c.d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill='#FFFFFF', outline=CORAL, width=3 * SS)
        c.d.text(q, str(n + 1), font=font(13 * SS, True), fill=CORAL, anchor='mm')
        c.d.text((q[0] + dx * SS, q[1] + dy * SS), f'{n + 1}. {t}', font=font(16 * SS, True), fill=NAVY, anchor=an)
    c.out().save(os.path.join(OUT, 'chain.png'), optimize=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[1:]
    for m in M:
        if only and m.name not in only: continue
        m.strip(os.path.join(OUT, m.name + '.png'))
        m.gif(os.path.join(OUT, m.name + '.gif'))
        print(m.name)
    if not only or 'sheets' in only:
        STANCES.strip(os.path.join(OUT, 'stances.png'), pw=220)
        index(); top(); chain()
        print('sheets')
