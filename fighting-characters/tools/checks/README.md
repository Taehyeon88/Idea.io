# 검사 도구

보여 주기 전에 스스로 찾는 도구다. 토라미 레이를 만들며 쓰던 것을 어느 캐릭터에나 쓰게 정리했다. 모두 파일을 고치지 않는다(`swap_model.py`만 새 파일을 만든다). `fighting-characters/`에서 실행하고, `blender`는 `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup`이다.

| 파일 | 언제 | 명령 |
|---|---|---|
| `contact.py` | **공격, 방어, 연기 동작을 보여 주기 전에 항상.** 어느 부위가 얼마나 깊이 닿는지, 팔다리가 자기 몸을 뚫는지 재고, 그 순간을 세 방향에서 가까이 그린다 | `blender 동작.blend -P tools/checks/contact.py -- 전체경로/결과.png [프레임 ...]` |
| `rig_diff.py` | 더미나 모델의 뼈대를 고친 뒤. 두 뼈대가 같아야 더미의 동작을 그대로 옮길 수 있다 | `blender -P tools/checks/rig_diff.py -- 더미.blend 모델.blend` |
| `swap_model.py` | 모델의 겉모습을 고친 뒤. 만들어 둔 동작은 그대로 두고 몸과 옷만 새 모델로 바꾼다. 끝나면 `dress_clip.py`를 다시 돌린다 | `blender 동작.blend -P tools/checks/swap_model.py -- 새모델.blend 결과.blend` |
| `arm_table.py` | 팔이나 손목이 어색할 때. 프레임마다 팔꿈치, 손목, 아래팔의 각도를 적는다. 조작 뼈가 아니라 실제 손뼈를 잰다 | `blender 동작.blend -P tools/checks/arm_table.py -- 첫프레임 끝프레임 .R` |
| `page_shot.mjs` | 3D 돌려보기를 크롬에서 열어 정해 둔 순간을 찍을 때. 목록은 `[{"n":"이름","btn":["누를 단추"],"t":0.5}]`, `t`는 재생 위치(0~1) | `node tools/checks/page_shot.mjs 돌려보기.html 출력폴더 목록.json` |
| `sound_levels.py` | 소리를 만든 뒤. 앞쪽 무음, 크기, 작은 스피커에서의 크기, 잘림을 잰다 | `python tools/checks/sound_levels.py 소리폴더` |

튀는 관절, 꺾인 손목, 발의 높이는 `tools/fight-anim/check.py`가 본다.

## contact.py 읽는 법

- 3cm까지는 단단히 맞은 것으로, 넘으면 `TOO DEEP`으로 적는다. 맞는 순간에 1cm 넘게 떨어져 있으면 `DOES NOT TOUCH`다.
- `SELF`는 두 프레임마다 본다. 배를 움켜쥐거나 손을 주머니에 넣는 것처럼 일부러 붙인 곳도 잡히므로, 그림을 보고 판단한다. 옷은 재지 않는다.
- 그림에서는 코트와 머리를 숨긴다. 살구색이 팔과 머리, 검정이 몸통, 파랑이 옷, 초록이 상대다. 확인용 그림이므로 결과물로 쓰지 않는다.
- 몸은 `Body`, 뼈대는 `Rig`, 상대는 `Opponent_Body`나 `Sack`, `Bag_Legs`여야 한다.

필요한 것: 파이썬의 numpy, scipy. `page_shot.mjs`는 Node 22 이상과 크롬.
