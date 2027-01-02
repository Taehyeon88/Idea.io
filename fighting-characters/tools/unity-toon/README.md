# 유니티 툰 셰이딩 시험

3D 캐릭터를 유니티에서 확정 그림처럼 보이게 하는 시험 프로젝트다. Unity 6000.3.12f1, URP 17.3. 결과는 `(제안)`이다.

![원화와 비교](../../characters/토라미-레이/model/unity-toon-compare.png)

왼쪽부터 원화, 유니티 화면, 차이다. 파랑은 원화에만, 주황은 모델에만 있는 곳, 보라는 색 구역이 다른 곳, 노랑은 그늘만 다른 곳이다.

## 보는 방법

1. Unity Hub에서 `Add project from disk`로 이 폴더(`tools/unity-toon`)를 연다.
2. `Assets/Scenes/ToonTest`를 열고 재생 버튼을 누른다.
3. 왼쪽 버튼으로 동작과 1초에 보여 줄 그림 수를 고른다. 왼쪽 끌기는 회전, 오른쪽 끌기는 높이, 휠은 거리다.

## 무엇이 그림처럼 보이게 하나

| 하는 일 | 파일 |
|---|---|
| 밝은 색과 그늘 색 중 하나만 쓰기, 외곽선 | `Assets/Toon/Shaders/ToonCharacter.shader` |
| 외곽선을 마지막에 그리기 (URP 렌더러 기능) | `Assets/Toon/Scripts/InkFeature.cs` |
| 캐릭터 전용 빛, 끊어 재생, 보는 방향에 맞는 부품 고르기 | `Assets/Toon/Scripts/ToonCharacter.cs` |
| 외곽선이 모서리에서 갈라지지 않게 하기 | `Assets/Toon/Editor/CharacterImporter.cs` |
| 재질과 장면 만들기 (메뉴 `Toon`) | `Assets/Toon/Editor/ToonSetup.cs` |

외곽선은 URP 렌더러에 `InkFeature`가 있어야 나온다. 다른 프로젝트로 옮길 때는 `Assets/Toon`과 캐릭터 폴더를 복사하고 쓰는 렌더러에 이 기능을 추가한다. 톤 매핑을 켜면 팔레트 색이 달라진다.

## 색, 선, 그늘 고치기

`Assets/Characters/<이름>/look.json`을 고친다. `toon.json`, `body_*.png`, FBX, `Materials`는 다시 만들어지므로 직접 고치지 않는다.

| 항목 | 뜻 | 고친 뒤 |
|---|---|---|
| `materials` | 재질의 밝은 색, 그늘 색, 그늘 경계(클수록 그늘이 넓다) | 메뉴 `Toon > 재질과 시험 장면 다시 만들기` |
| `paint` | 몸 그림의 색을 원화 색으로 바꾸는 표 | 모델 다시 내보내기, 그다음 위 메뉴 |
| `line_scale`, `line_width` | 외곽선 배율, 그려 넣은 선의 굵기(m) | 같음 |
| `drawn_*`, `dark` | 붕대 선을 찾는 밝기와 굵기(`drawn_edge`가 작을수록 굵다), 붕대 선으로 잘못 읽으면 안 되는 검은 옷의 색 | 같음 |
| `linings` | 코트 안감 그늘의 높이와 기울기 | 같음 |
| `inside_only` | 안쪽에서만 그릴 안감(`부품/재질`). 양면으로 그리면 코트가 크게 휘날릴 때 겉감 밖으로 비친다. 코트의 겉감도 여기에 적는다. 밑단이 접힐 때 안감 위로 검게 비치는 것을 줄인다 | 메뉴 `Toon > 재질과 시험 장면 다시 만들기` |
| `front_clips` | 정면용 옷을 쓰는 동작. 나머지는 측면용 옷을 쓴다. `drape.py`와 `viewer.html`의 목록도 함께 고친다. | 위 메뉴 |
| `mirror` | `true`면 캐릭터를 좌우로 뒤집어 세운다. 왼쪽 옆모습에 맞춘 모델이 화면 오른쪽을 보게 할 때 쓴다 | 같음 |

캐릭터 폴더가 여럿이면 마지막 폴더의 캐릭터만 켜진다. 다른 캐릭터는 장면에서 켜거나, 그림을 뽑을 때 `-char 폴더이름`으로 고른다.

메뉴는 시험 장면을 새로 만든다. 장면을 손으로 고쳤다면 다른 이름으로 저장해 둔다.

## Blender에서 다시 가져오기

이 폴더에서 실행한다. 모델이나 동작을 고친 뒤에 필요하다.

```bash
blender -b --factory-startup ../../characters/토라미-레이/model/torami-rei.blend -P export_unity.py -- model Assets/Characters/ToramiRei
blender -b --factory-startup ../../characters/토라미-레이/animation/torami-rei-idle-model.blend -P export_unity.py -- clip Assets/Characters/ToramiRei
```

버텍스 컬러에 그림 정보를 담는다. R은 빛 치우침(0.5 보통, 1 항상 밝음, 0 항상 그늘), G는 선 굵기(1 = 8mm), B는 그려 넣은 선이다. 부품에 `shade_bias` 속성이 있으면 R에 더해, 그늘 경계를 원화에 맞추면서도 빛에 반응하게 한다.

## 원화와 얼마나 같은지 재기

편집기를 닫고 실행한다. 비교할 그림과 시점은 `Assets/Characters/<이름>/compare.json`에 적는다. numpy와 opencv가 있는 파이썬이 필요하다.

```bash
python compare.py Assets/Characters/ToramiRei 결과.png --build
```

모델, 선, 색을 고칠 때마다 실행해 점수가 내려간 곳을 본다. 점수만 믿지 말고 저장된 그림을 직접 본다.

## 창 없이 그림 뽑기

```bash
Unity -batchmode -projectPath . -build -executeMethod ToonShots.Run -shots "front|Stance_Front|0|0|.92|1.96|800|900|0"
```

값의 순서는 `ToonShots.cs` 위쪽에 있다. `Shots/`에 두 배 크기로 저장된다. `-build`는 재질과 장면을 먼저 다시 만든다.

## 조심할 것

- 편집기에서 되는 `AnimationClip.SampleAnimation`은 실행 중에는 움직이지 않는다. 실행 중에는 Animator와 Playable로 재생한다.
- 선 굵기가 0인 꼭짓점을 화면 밖으로 보내지 않는다. 굵기가 있는 점과 한 삼각형에 섞이면 화면을 가로지르는 검은 덩어리가 된다. 픽셀에서 지운다.
- 몸의 외곽선은 다른 부품보다 더 뒤로 민다(`ToonSetup.cs`의 `_InkBack`, 9mm). 줄이면 콧볼과 팔꿈치 접힌 곳에 검은 점이 비친다. 브라우저 보기(`viewer.html`)에도 같은 값이 있다.
- 어느 부품이 잘못 그려지는지 모를 때는 `-shots` 줄의 열한 번째 칸에 숨길 부품 이름을 쉼표로 적어 하나씩 빼 본다.
- 동작 FBX와 모델 FBX의 뼈 경로가 같아야 한다. 그래서 `preserveHierarchy`를 켠다.
- 화면이 꺼진 원격 PC에서는 빌드한 실행 파일이 창을 띄우다 멈추거나 꺼진다(DXGI 887a0022). 창 없는 렌더는 된다.
