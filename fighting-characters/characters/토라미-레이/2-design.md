# 토라미 레이 디자인

**정면 확정 시안:** [design-front-v5.png](images/design-front-v5.png)

사용자가 고른 [v5-front-2002-b.png](images/candidates/v5-front-2002-b.png)의 색을 팔레트 값으로 맞춘 그림이다. 몸, 얼굴, 자세는 바꾸지 않았다. 남은 방향과 포즈는 이 그림을 기준으로 만든다.

**네 방향 확정 시안:** [design-turnaround-v8.png](images/design-turnaround-v8.png). 왼쪽부터 정면, 좌측, 우측, 후면이며 머리 끝에서 발끝까지의 높이를 정면에 맞췄다. 낱장은 [좌측](images/design-left-v8.png), [우측](images/design-right-v8.png), [후면](images/design-back-v8.png)이다.

**대기(기본 전투 자세) 확정 시안:** [keypose-idle-v21.png](images/keypose-idle-v21.png). 실루엣은 [keypose-idle-v21-check.png](images/keypose-idle-v21-check.png)에 있다. 이전 안인 [stance-taunt-v9.png](images/stance-taunt-v9.png)와 [stance-guard-v9.png](images/stance-guard-v9.png)는 쓰지 않는다.

- 색감 참고: 만화 「スーパーの裏でヤニ吸うふたり」(地主) 1권 표지. 가라앉은 남청, 자주빛 붉은색, 크림색 빛의 톤만 참고하고 인물과 의상은 옮기지 않는다.
- 고르지 않은 후보: [v5-front-compare.png](images/candidates/v5-front-compare.png), 체형을 더 키운 [v6-front-compare.png](images/candidates/v6-front-compare.png)
- 쓰지 않는 이전 시안: [design-sheet-v2.png](images/design-sheet-v2.png), [stance-idle-v1.png](images/stance-idle-v1.png)

**3D 모델의 기준 그림 (확정):** 몸, 코트, 바지는 대기 키포즈 [keypose-idle-v21.png](images/keypose-idle-v21.png), 얼굴은 정면 [design-front-v5.png](images/design-front-v5.png)을 따른다. **게임에서 보이는 옆얼굴과 가슴 옆선은 [design-side-ear.png](images/design-side-ear.png)를 따른다.** 두 그림이 서로 다른 곳은 이 기준으로 정한다.

**3D용 참고 그림 (제안):** 코트를 걷은 [운동복 전신](images/ref-body-v1.png), [민머리 두상](images/ref-head-v1.png). 가려진 부분은 지어낸 것이다. 3D 모델은 [model/README.md](model/README.md)에 있다.

## 디자인 키워드

고고함, 날카로움, 조용한 도발, 묵직한 몸, 보스의 카리스마

## 실루엣과 체형

- 실루엣의 특징: 어깨에 걸친 롱코트의 큰 삼각형, 그 안에서 넓게 버틴 두 다리, 붕대로 두툼해진 두 손
- 키와 체형: 덩치가 있는 성인 체형. 넓은 어깨, 탄탄한 팔, 큰 가슴, 잡힌 허리, 넓은 골반과 굵은 허벅지. 근육은 울퉁불퉁하게 부풀리지 않는다. 약 6.4등신. 키는 약 178cm (키는 제안)
- 기본 자세: 두 발을 벌리고 곧게 선다. 전투 자세는 앞무릎을 굽히고 허리를 편 채, 고개만 숙이고 두 주먹을 가슴 앞에 세운다.

## 얼굴과 표정

- 인상: 끝이 올라간 가는 눈, 반쯤 내린 눈꺼풀, 곧고 날카로운 눈썹, 산호색 눈, 옅은 화장
- 피부: 밝고 혈색 있는 피부색
- 대표 표정: 고개를 조금 숙이고 상대를 똑바로 보는 무표정
- 드물게 보이는 표정: 궁지에 몰려 피가 끓을 때 올라가는 입꼬리

## 의상과 소품

- 머리: 한쪽으로 넘긴 긴 검은 생머리. 안쪽은 산호색
- 겉옷: 소매를 끼우지 않고 걸친 검은 롱코트. 안감은 무늬 없는 산호색
- 상의와 하의: 검은 민소매 터틀넥, 통 넓은 남색 정장 바지
- 허리: 가라데 띠처럼 묶어 두 끝을 늘어뜨린 산호색 띠
- 손: 주먹부터 팔뚝까지 감은 흰 붕대
- 신발: 굽이 낮은 검은 구두
- 귀와 귀걸이: **게임에서 보이는 옆모습에 귀와 귀걸이가 반드시 보인다.** 귀걸이는 밝은 짚색 둥근 고리 안에 원판이 매달린 모양이다.
- 가르마와 앞머리: 긴 앞머리는 귀걸이가 보이는 귀의 반대쪽으로 넘긴다. 확정한 네 방향 그림은 좌우가 반대이고 귀걸이도 물방울 모양이다. 그림을 다시 맞출지는 TBD
- 소품: 입에 문 담배
- 문신: 등에만 늑대 문신. 정면에서는 보이지 않는다. (제안)

## 색상

| 역할 | 팔레트 번호 | 밝은 면, 그늘(HEX) | 쓰이는 곳 | 넓이(%) |
|---|---|---|---|---|
| 주색 | 12 에보시 남색 | #363A67, #1C2542 | 바지 | 약 31 |
| 보조색 | 6 두건 산호 | #D55766, #863B42 | 코트 안감, 허리띠, 머리 안쪽, 눈 | 약 10 |
| 강조색 | 2 짚 | #B49A76, #726258. 귀걸이 고리의 밝은 면은 #E3CD98 (제안) | 귀걸이 | 1 미만 |
| 세지 않는 색 | - | 검정, 피부색, 흰색 | 코트, 상의, 머리, 구두, 외곽선, 피부, 붕대, 담배 | 나머지 |

## 상징 요소

- 걸친 코트: 가만히 서면 검정, 움직이면 안감의 산호색이 드러난다. 상대를 붙잡는 순간 어깨에서 떨어진다. (제안)
- 붕대 감은 손: 한번 붙잡으면 놓지 않는 손 (제안)
- 담배: 이기면 손으로 빼며 "나쁘지 않네."라고 말한다.

## 성격과의 연결

| 디자인 선택 | 근거가 되는 성격 |
|---|---|
| 겉은 검정, 안감은 산호색 | 조용한 겉모습 안에서 강자를 만나면 끓는 피 |
| 소매를 끼우지 않은 코트 | 서두르지 않고 조용히 도발하는 여유 |
| 날카로운 앞머리, 눈매, 코트 깃 | 고고하고 날카로운 늑대의 기질 |
| 덩치 있는 몸과 넓게 디딘 발 | 싸움을 피하지 않는 태도, 보스의 피에서 오는 위압감 |
| 붕대로 두툼해진 손 | 놓아주는 법을 모르는 소유욕, 붙잡는 기술 |
| 통 넓은 정장 바지와 산호색 띠 | 보스의 딸이라는 출신과 극진 가라데 |

## 피해야 할 요소

- 늑대 귀, 꼬리, 털가죽처럼 기질을 그대로 옮긴 장식
- 호랑이 무늬를 비롯한 동물 무늬
- 온몸의 장신구
- 색감 참고작 인물의 앞머리, 초커, 가죽 재킷, 밝은 부츠
- 단발, 붉은 입술, 입가의 점: v1에서 술집 마담처럼 보인다는 의견이 있었다.
- 참고 이미지 속 캐릭터의 머리 모양과 의상 조합을 그대로 옮기는 것

## 이미지 프롬프트

ComfyUI와 Anima로 생성한다. 방법은 `references/image-generation.md`에 있다.

| 그림 | 프롬프트 |
|---|---|
| 정면 | [prompt-v5-front.txt](images/candidates/prompt-v5-front.txt), 시드 2002. 뽑은 뒤 가슴 폭을 키우고 색을 보정했다. |
| 후면 | [prompt-v7-back.txt](images/candidates/prompt-v7-back.txt), 시드 2002 |
| 좌측 | [prompt-v7-left.txt](images/candidates/prompt-v7-left.txt), 시드 2003. 소매 단추를 지웠다. |
| 우측 | [prompt-v7-right.txt](images/candidates/prompt-v7-right.txt), 시드 2002 |
| 대기 (확정) | 바탕은 [prompt-v16-idle.txt](images/candidates/prompt-v16-idle.txt)로 뽑은 [v16-idle-a.png](images/candidates/v16-idle-a.png). 얼굴과 구두는 확정한 우측 그림에서 옮기고, 두 팔은 극진 가라데 사진의 자세를 바탕으로, 확정한 좌우측 그림의 선과 붕대에 맞춰 새로 그렸다. |
| 운동복 전신, 민머리 두상 (제안) | [prompt-ref-body-v1.txt](images/candidates/prompt-ref-body-v1.txt) 시드 3, [prompt-ref-head-v1.txt](images/candidates/prompt-ref-head-v1.txt) 시드 1. 확정 정면을 고친 밑그림([전신](images/candidates/ref-body-v1-rough.png), [두상](images/candidates/ref-head-v1-rough.png)) 위에 세기 0.5로 다시 그렸다. |
| 달리기 (제안) | [prompt-v11-run.txt](images/candidates/prompt-v11-run.txt), 시드 5300, 1024x1024. 띠는 따로 그려 넣었다. |
| 방어 (제안) | [prompt-v12-block.txt](images/candidates/prompt-v12-block.txt), 시드 5302, 1024x1024. 잘린 코트 끝과 안감은 이어 그렸다. |
| 기본 공격 (제안) | [prompt-v11-punch.txt](images/candidates/prompt-v11-punch.txt), 시드 5100, 1216x896. 띠는 무늬를 없애고 다시 그렸다. |

네 방향은 뽑은 뒤 앞머리, 구두, 귀걸이를 정면에 맞춰 부분만 고쳤다. 우측 얼굴은 좌측 얼굴을 뒤집어 맞췄다. 고치기 전 그림은 `images/candidates/`의 v7 파일이다.

모델은 정확한 HEX를 지키지 못하므로, 뽑은 뒤 색을 팔레트 값으로 보정한다.

## 풀어야 할 문제

- 후면의 코트 밑단이 둥글고 뒤트임이 있어 정면과 다르다.
- 좌우측은 발 간격이 정면보다 좁다.
- 상의가 완전히 검어서 몸의 입체감이 약하다.
- 강조색인 짚색이 귀걸이에만 있어 거의 보이지 않는다. 넓힐 곳은 TBD
