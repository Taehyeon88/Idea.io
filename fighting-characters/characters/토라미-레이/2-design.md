# 토라미 레이 디자인

현재 시안: [stance-idle-v1.png](images/stance-idle-v1.png). 프로토타입의 전란기 일본풍에 맞춰 고친 격투용 디자인이다. (제안)

이전 현대풍 시안: [design-sheet-v2.png](images/design-sheet-v2.png), 현대풍 격투용 비교안: [stance-modern-sheet.jpg](images/candidates/stance-modern-sheet.jpg)

## 디자인 키워드

도도함, 절제된 검정, 숨은 호랑이, 어른스러운 매력

## 실루엣과 체형

- 실루엣의 특징: 어깨에 걸친 하오리와 넓은 하카마가 만드는 큰 삼각형, 그 안의 가는 허리
- 키와 체형: 큰 키, 풍만한 가슴과 골반, 잘록한 허리, 긴 다리의 모래시계형 성인 체형. 어깨는 넓고 팔은 탄탄하되 근육을 부풀리지 않는다. 약 7.2등신
- 기본 자세: 낮고 넓게 버틴 가라데 자세. 자세한 내용은 `3-animation.md`

## 얼굴과 표정

- 인상: 눈꼬리가 올라간 반쯤 감긴 눈, 날카로운 눈썹, 옅은 화장
- 대표 표정: 담뱃대를 문 무표정에 가까운 옅은 비웃음
- 드물게 보이는 표정: 싸움이 즐거워 눈을 크게 뜬 웃음 (제안)

## 의상과 소품

- 머리: 허리까지 내려오는 검은 생머리. 안쪽 가닥은 호박색
- 겉옷: 소매를 끼우지 않고 걸친 검은 하오리. 안감은 호랑이 무늬
- 상의와 하의: 재색 민소매 높은 깃 상의, 옆트임이 있는 검은 하카마, 검은 각반, 굽 없는 짚신형 샌들
- 손: 손목부터 손등까지 감은 흰 붕대
- 허리: 넓은 진홍색 오비와 늘어진 띠, 금색 장식
- 피어싱: 왼쪽 귀에만 스터드 2개와 작은 링 1개
- 소품: 입에 문 긴 담뱃대

## 색상

| 역할 | 색상(HEX) | 쓰이는 곳 |
|---|---|---|
| 주색 | 먹색 #1D1B23 | 하오리, 하카마, 각반 |
| 보조색 | 재색 #393643 | 상의 |
| 강조색 | 호박 #D98F27 | 눈, 머리 안쪽, 하오리 안감 |
| 포인트 | 진홍 #A3212B | 허리띠 |

## 상징 요소

- 호랑이: 이름의 虎, 세로 동공의 호박색 눈, 하오리 안감의 무늬, 호랑이의 턱처럼 벌린 앞손
- 담뱃대: 여유의 표시. 담뱃대가 입에서 떨어지는 순간이 진심이 되는 순간이다. (제안)

## 성격과의 연결

| 디자인 선택 | 근거가 되는 성격 |
|---|---|
| 겉은 검정, 안감은 호랑이 무늬 | 숨기려 해도 움직이면 드러나는 태생 |
| 소매를 끼우지 않은 하오리 | 상대를 앞에 두고도 서두르지 않는 여유 |
| 반쯤 감긴 눈 | 상대를 쉽게 인정하지 않는 도도함 |
| 허리까지 내려오는 곧은 장발 | 꾸미지 않아도 드러나는 기품과 위압감 |
| 진홍색 허리띠 | 겉으로 드러내지 않는 싸움에 대한 열기 |
| 한쪽 귀에만 있는 피어싱 | 과시하지 않는 작은 반항 |
| 붕대를 감은 맨손 | 무기 없이 제 손으로 끝내는 고집 |
| 넓은 하카마와 굽 없는 신발 | 물러서지 않고 버티는 묵직함 |

## 피해야 할 요소

- 온몸의 장신구나 과한 피어싱
- 프로토타입의 수둔 시노비와 겹치는 요소: 높이 묶은 머리, 붉은 테두리의 검은 옷, 뒤로 날리는 붉은 천
- 겉감까지 드러난 호랑이 무늬: 숨은 것이 드러나는 효과가 사라진다.
- 단발, 붉은 입술, 입가의 점: v1에서 술집 마담처럼 보인다는 의견이 있었다.
- 참고 이미지 속 캐릭터의 머리 모양과 의상 조합을 그대로 옮기는 것

## 이미지 프롬프트

Anima로 생성한다. 방법은 `references/image-generation.md`에 있다. 이전 현대풍 프롬프트는 `images/candidates/prompt-test-b.txt`에 있다.

**기본 자세** (시드 2001, 896x1088, 26스텝)

> masterpiece, best quality, newest, safe, 1girl, solo, mature female, beautiful face, tall, curvy, hourglass figure, narrow waist, full body, (from side:1.3), facing right, profile, (fighting stance:1.6), (wide stance:1.4), (bent knees:1.4), karate, (bent elbow:1.3), open hand raised in front of chest, claw pose, other hand clenched fist at waist, (very long hair:1.4), waist-length hair, straight hair, hair flowing behind back, black hair, amber inner hair, colored inner hair, swept bangs, long sidelocks, amber eyes, slit pupils, half-closed eyes, tsurime, expressionless, kiseru in mouth, smoke, ear piercing, black haori draped over shoulders, haori with empty sleeves, tiger print lining, grey sleeveless high collar top, japanese clothes, wide red obi, hanging red sash, gold ornament, black hakama, side slit, black leg wraps, black tabi, flat sandals, bandaged hands, simple background, grey background. A single idle stance sprite for a 2D side-scrolling fighting game. A 27-year-old elegant and intimidating adult woman, the daughter of an outlaw boss in a war-torn feudal Japan, holds a low and rooted karate guard, waiting for an unseen opponent on the right. Her feet are planted wide apart and her knees are bent. Her front elbow is bent with the open hand held at chest height like a tiger's jaw, and her rear fist is chambered at her hip. A black haori rests on her shoulders with its sleeves hanging empty, and its lining shows an amber and black tiger stripe pattern. Thin outlines, clear cel shading, soft rim light.

**제외 태그**

> worst quality, low quality, artist name, blurry, jpeg artifacts, chromatic aberration, bad hands, extra fingers, extra arms, child, loli, short hair, bob cut, muscular female, bulky arms, outstretched arm, punching, floating object, thick white outline, nude, nsfw, text, watermark, multiple views
