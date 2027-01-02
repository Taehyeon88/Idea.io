# 애니메이션 목록 화면

믹사모의 애니메이션 탭처럼, 작은 화면들이 각각 움직이고 고르면 크게 재생되는 HTML을 만든다. 모델과 동작, 타격 연출은 3D 돌려보기에서 가져오므로 **돌려보기를 먼저 새로 만든다.**

```bash
python tools/gallery/gallery.py characters/토라미-레이/torami-rei-viewer.html tools/gallery/gallery.tpl.html 결과.html
```

동작의 이름과 설명은 `gallery.tpl.html`의 `INFO`, 제목의 캐릭터 이름도 그 파일에 있다. 지금은 토라미 레이의 것이라 다른 캐릭터를 만들 때 바꿔야 한다.
