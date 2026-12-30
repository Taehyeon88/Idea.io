# 토라미 레이 3D 더미 모델

확정한 정면 [design-front-v5.png](../images/design-front-v5.png)의 비율에 맞춘 더미다. 나중에 만들 실제 캐릭터 모델을 대신해 체형과 포즈를 확인하는 데 쓴다. 코트와 긴 머리는 넣지 않았고, 옷은 몸의 형태가 보이도록 몸에 붙게 만들었다.

![네 방향](preview-turnaround.png)

![확정 그림과 비교](preview-compare.png)

파란 선이 모델이다. 좌측 그림은 몸통이 살짝 앞쪽으로 돌아 있어, 정측면과 25도 돌린 윤곽을 함께 비교했다.

![좌측 그림과 비교](preview-compare-side.png)

![포즈](preview-poses.png)

![얼굴, 손, 발](preview-detail.png)

## 파일

| 파일 | 용도 |
|---|---|
| `torami-rei-body.blend` | 원본. Blender 5.3에서 만들었다. IK가 들어 있고, 수정은 여기서 한다. |
| `torami-rei-body.glb` | 엔진, 뷰어용. 포즈 일곱 개 포함. IK 조작 뼈는 없음 |
| `torami-rei-body.fbx` | 엔진용. 포즈는 없고 기본 자세만 있다. |

## 수치

| 항목 | 값 |
|---|---|
| 키, 비율 | 약 178cm (키는 제안), 약 6.8등신. 디자인 기준은 약 6.4등신이며, 더미는 이대로 쓴다. |
| 뼈 | 몸과 전체 이동용 55개, IK 조작용 8개(`.blend`에만 있음). 손가락은 마디마다 하나, 발가락은 발마다 하나, 눈은 좌우 하나씩 |
| 면 | 몸 원본 약 1만 면. GLB 전체는 약 12만 삼각형 |
| 가중치 | 정점마다 뼈 네 개 이하 |

머리카락(`Hair_Cap`, `Hair_Locks`)과 띠(`Belt`, `Belt_Knot`)는 별도 오브젝트라 숨기거나 지울 수 있다.

## 포즈 잡는 법 (Blender)

`Rig`를 고르고 포즈 모드로 들어간다.

| 뼈 | 하는 일 |
|---|---|
| `ik_foot.L`, `ik_foot.R` | 발의 위치와 방향. 골반을 움직여도 발은 제자리에 남는다. |
| `ik_hand.L`, `ik_hand.R` | 손의 위치와 방향 |
| `pole_leg.L`, `pole_leg.R` | 무릎이 향하는 쪽 |
| `pole_arm.L`, `pole_arm.R` | 팔꿈치가 향하는 쪽 |
| `hips` | 골반과 상체 이동 |
| `root` | 캐릭터 전체 이동 |

손발 조작 뼈의 사용자 속성 `IK`를 0으로 바꾸면 그 팔이나 다리는 뼈를 직접 돌리는 방식(FK)이 된다.

## 확정 그림과 다른 점

- 바지는 통이 넓지 않고 몸에 붙는다. 구두 대신 맨발이다.
- 측면 턱 끝은 그림보다 조금 낮다. 정면과 좌측 그림의 턱 높이가 달라 그 사이로 맞췄다.
- 귀걸이, 담배, 코트, 허리까지 내려오는 머리는 없다.

## 출처

몸의 기본 메시는 Blender 공식 [Human Base Meshes v1.4.1](https://download.blender.org/demo/asset-bundles/human-base-meshes/)의 `Body Female - Realistic`(제작 Dan Ulrich, CC0)이다. 이 메시의 비율, 얼굴, 부피를 고치고 뼈대, 가중치, 색, 눈, 머리, 띠를 새로 만들었다.
