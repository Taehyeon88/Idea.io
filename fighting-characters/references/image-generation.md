# 시안 이미지 생성 방법

ComfyUI와 Anima로 생성한다. 설치 위치는 `C:\Tae\ComfyUI`다. 2026-12-29에 GTX 1060 6GB PC에 설치했고, 832x1216 한 장이 78초 걸렸다(모델을 처음 불러오는 시간 포함).

- ComfyUI v0.50.0 포터블(cu126), 모델 `anima-turbo-v1.2`, 10단계, CFG 1
- CFG 1에서는 제외 태그가 적용되지 않는다. 빼고 싶은 것은 프롬프트에 원하는 모습으로 바꿔 적는다.
- 이전 시안(v1~v2 시기)은 RTX 5060 PC에서 36단계로 만들었다. 모델과 설정이 달라 같은 시드로도 같은 그림이 나오지 않는다.

## 부분만 다시 그리기

밑그림이나 확정 그림을 넣고 그림체를 유지한 채 다시 그릴 때는 `character-3d-model` 스킬의 `scripts/anima.py`를 쓴다. 서버만 켜져 있으면 되고 ComfyUI의 위치와 상관없다. RTX 5060 Ti PC에는 `D:\Data\ComfyUI_windows_portable_nvidia\ComfyUI_windows_portable`에 같은 모델이 있다.

## 서버 실행

```powershell
Set-Location C:\Tae\ComfyUI\app\ComfyUI_windows_portable; .\python_embeded\python.exe -s ComfyUI\main.py --windows-standalone-build --listen 127.0.0.1 --disable-auto-launch
```

이 PC에서만 접속된다: http://127.0.0.1:8188

## 생성

```powershell
& 'C:\Tae\ComfyUI\app\ComfyUI_windows_portable\python_embeded\python.exe' -s 'C:\Tae\ComfyUI\generate.py' --prompt-file <프롬프트.txt> --negative-file <제외.txt> --out <캐릭터>\images\candidates --name <이름> --count 4 --seed 1000
```

- 같은 시드와 프롬프트로 같은 구도를 다시 뽑을 수 있다.
- 사용한 프롬프트는 결과 옆에 `prompt-<이름>.txt`로 남긴다.
- 모든 캐릭터는 성인으로 그리고, 프롬프트에 `safe`를 유지한다.

## 라이선스

Anima 모델은 비상업용이다. 공식 모델 페이지는 생성한 이미지를 유료 게임의 콘셉트 아트나 에셋으로 쓰는 것을 허용한다. 모델 자체를 게임에 넣으려면 별도 계약이 필요하다. 출시 전에 원문을 다시 확인한다: https://huggingface.co/circlestone-labs/Anima
