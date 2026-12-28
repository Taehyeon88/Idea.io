# 시안 이미지 생성 방법

이 PC의 ComfyUI와 Anima로 생성한다. 장당 약 40초(832x1216, 36스텝, RTX 5060)이다.

## 서버 실행

`C:\Tae\ComfyUI\app\ComfyUI_windows_portable\run_nvidia_gpu.bat`을 실행한다. 이 PC에서만 접속된다: http://127.0.0.1:8188

## 생성

```powershell
& 'C:\Tae\ComfyUI\app\ComfyUI_windows_portable\python_embeded\python.exe' -s 'C:\Tae\ComfyUI\generate.py' --prompt-file <프롬프트.txt> --negative-file <제외.txt> --out <캐릭터>\images\candidates --name <이름> --count 4 --seed 1000
```

- 같은 시드와 프롬프트로 같은 구도를 다시 뽑을 수 있다.
- 사용한 프롬프트는 결과 옆에 `prompt-<이름>.txt`로 남긴다.
- 모든 캐릭터는 성인으로 그리고, 프롬프트에 `safe`를 유지한다.

## 라이선스

Anima 모델은 비상업용이다. 공식 모델 페이지는 생성한 이미지를 유료 게임의 콘셉트 아트나 에셋으로 쓰는 것을 허용한다. 모델 자체를 게임에 넣으려면 별도 계약이 필요하다. 출시 전에 원문을 다시 확인한다: https://huggingface.co/circlestone-labs/Anima
