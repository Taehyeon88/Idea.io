# 격투 게임 화면 애니메이션 도구

더미 3D 모델을 옆에서 보는 격투 게임 화면에 세우고, 동작을 만들고, 영상으로 뽑는 Blender 스크립트다. Blender 5.3에서 확인했다.

| 파일 | 하는 일 |
|---|---|
| `scene.py` | 카메라, 바닥, 회색 상대, 조명, 실루엣 화면 |
| `rigkit.py` | 골반, 몸통, 손발을 위치와 방향으로 지정해 키를 넣는 함수 |
| `stance.py` | 확정된 대기 자세. 모든 동작이 여기서 시작하고 돌아온다. |
| `limbs.py` | 팔다리를 뼈의 방향과 무릎 각도로 지정해 프레임마다 키를 넣는 함수. 발차기처럼 크게 휘두르는 동작에 쓴다 |
| `kick.py` | 뒷발 중단차기 초안. 허동호 사범의 `mid-whip`을 따른다. 지금은 `build_guard.py`의 상대가 찬다. 높이와 방향을 바꿀 수 있고 좌우를 뒤집을 수 있다 |
| `build_idle.py` | 토라미 레이의 대기(호흡) |
| `build_punch.py` | 토라미 레이의 정권과 상대의 반응. 새 동작의 본보기 |
| `mixamo.py` | 믹사모 FBX를 읽어 더미 뼈대의 동작으로 바꾼다. 몸 길이의 차이, 처음 자세의 차이, 손가락까지 맞춘다 |
| `build_run.py` | 토라미 레이의 제자리 달리기. 느낌은 `bounce`(출렁)로 정했다. 믹사모 동작의 팔, 손목, 상체의 비틀림은 그대로 두고 무게만 바꾼다. `-- 결과.blend Running.fbx`로 실행하고, 끝에 `bounce`(출렁, 기본), `bouncy`(더 출렁), `level`(평평), `raw`(원본 그대로) 가운데 하나를 붙인다 |
| `build_run_ends.py` | 토라미 레이의 달리기 출발과 멈춤. 완성된 대기와 달리기 클립(`-model.blend`)에서 양 끝 자세를 읽어 이음매 없이 잇는다. 대기나 달리기를 고치면 이것도 다시 만든다. `-- 결과.blend start` 또는 `stop`으로 실행한다. 박자, 높이, 기울기는 `2. the plan`의 숫자에서 고친다. 매 프레임까지 나아간 거리는 `action['travel']`에 들어 있다 |
| `build_jump.py` | 토라미 레이의 점프 초안(제안). 제자리에서 힘껏 뛰고 무겁게 떨어진다. 주먹은 대기 자세로 가슴에 붙어 있고 착지할 때만 눌린다. 박자와 높이는 위쪽 숫자에서 고친다 |
| `build_guard.py` | 토라미 레이의 서서 막기 초안(제안). 두 팔과 몸통을 붙여 상대의 중단차기를 받는다. 모든 부위가 한 번에 닫힌다. 팔의 모양은 `LEAD_ARM`, `REAR_ARM`, 박자는 위쪽 숫자에서 고친다 |
| `skills.py` | 토라미 레이의 공격 스킬 초안(제안). A 앞손 정권, B 뒷손 정권, C 뒷발 하단차기와 각각을 맞은 상대의 반응. 허동호 사범의 `combo-pull`, `combo-a`, `low-fold`를 따른다. 모든 스킬은 대기에서 시작해 두 발이 제자리인 대기로 끝난다. 박자는 위쪽의 `A`, `B`, `C`에서 고친다(`HIT` 닿는 프레임, `OUT` 다음 스킬이 끼어들 수 있는 프레임) |
| `build_combo.py` | 스킬을 하나씩, 그리고 이어서 보여 주는 장면. 결과 파일 뒤에 `A B C AC ABAC`처럼 적은 순서대로 한 줄로 잇는다. 스킬의 동작은 바꾸지 않고, 끼어든 뒤 `MIX` 프레임만 앞 동작과 섞는다. 없는 스킬을 적으면 멈춘다. 상대가 아직 맞는 중일 때 다시 맞으면 `HURT` 프레임을 섞고, 대기로 돌아온 뒤에 맞으면 섞지 않는다 |
| `finish_ui.py` | 열었을 때 나오는 화면을 정리해 저장한다. 창이 잠깐 뜬다. |
| `check.py` | 관절이 튀는 곳, 손발이 목표에서 벗어난 곳, 반복 이음새를 찾는다. |
| `shots.py`, `video.py` | 프레임 렌더와 MP4. `color` 대신 `diag`를 쓰면 비스듬한 앞에서 찍는다. `color+`처럼 `+`를 붙이면 점프가 다 보이도록 뒤로 물러난다 |
| `dress_clip.py` | 실제 캐릭터 모델로 만든 동작에 코트, 머리, 띠의 흔들림을 굽는다. 옆모습용 부품을 켜고, 상대는 회색 더미로 되돌린다. 제자리 달리기에는 맞바람을 넣고, 뒤로 빠지는 팔에 코트가 밀리게 한다. 세기는 `swing.py`의 `WIND`에서 고친다. 달리기의 출발과 멈춤은 프레임마다 바뀌는 속도를 읽고, 속도가 붙거나 줄 때 옷이 쏠리게 한다. 세기는 `PULL`에서 고친다. 이때는 앞뒤 동작의 완성된 파일이 결과와 같은 폴더에 있어야 한다. 두 발이 뜨는 동작에서는 떨어지는 속도만큼 코트와 머리를 들어 올린다. 세기는 `LIFT`에서 고친다. 발끝을 뻗는 동작은 `-- hem`을 붙여 바지 밑단이 발에 끌리지 않게 한다(점프, 달리기, 달리기의 출발과 멈춤, 스킬과 콤보). 몸통이 크게 도는 스킬과 콤보는 `sleeves`도 붙여 빈 소매를 코트에 묶는다. 묶지 않으면 소매와 앞섶에 걸친 흰 테두리가 찢어진다. |

```bash
blender -b --factory-startup 더미.blend -P build_punch.py -- 결과.blend
blender --factory-startup 결과.blend -P finish_ui.py
blender -b --factory-startup 결과.blend -P check.py
blender -b --factory-startup 결과.blend -P shots.py -- 임시/color color
blender -b --factory-startup 결과.blend -P shots.py -- 임시/silhouette silhouette
blender -b --factory-startup -P video.py -- 결과.mp4 임시/color:2:1:1 임시/color:1:4:1 임시/silhouette:1:1:1
```

실제 캐릭터 모델을 쓸 때는 더미 대신 `model/torami-rei.blend`로 같은 `build_*.py`를 실행한 뒤, 바로 이어서 흔들림을 굽는다. 반복 동작에는 `loop`를 붙인다. 처음 자세로 돌아오는 동작은 옷도 처음 모양으로 내려앉게 한다. 몸의 키를 고친 뒤에도 이것만 다시 실행하면 된다.

```bash
blender -b --factory-startup torami-rei.blend -P build_idle.py -- 결과.blend
blender -b --factory-startup 결과.blend -P dress_clip.py -- loop
```

`video.py`의 숫자는 순서대로 반복 횟수, 느리게 하는 배수, 그림을 끊는 간격이다.

**`build_*.py`를 다시 실행하면 블렌더에서 손으로 고친 내용이 사라진다.** 그래서 결과 파일이 이미 있으면 멈추고, `--force`를 붙여야 덮어쓴다. 손으로 고친 뒤 영상만 새로 뽑을 때는 `shots.py`부터 실행한다.
