# SafeAlley 서비스 VM과 GPU 서버 운영

서비스 VM에서는 Nginx·FastAPI·PostGIS·날씨 배치를 실행합니다. 별도 GPU 서버에서는 Ollama·Whisper·Laya를 실행합니다. 모델 요청은 VM의 Docker 내부 전달기와 VM 전용 SSH 터널을 거쳐 GPU 서버 루프백으로 전달됩니다.

| 기능 | GPU 서버 모델 | GPU 서버 루프백 | VM의 SSH 루프백 | VM 백엔드 주소 |
| --- | --- | --- | --- | --- |
| 최종 요청 해석 | Ollama `gemma4:e4b-it-q8_0` | `127.0.0.1:11434` | `127.0.0.1:21441` | `http://host.docker.internal:11441` |
| 음성 인식 | Whisper `small`, CUDA | `127.0.0.1:18081` | `127.0.0.1:21442` | `http://host.docker.internal:11442` |
| 입력 중 조건 미리보기 | Laya 4차 `Laya4_best3300`, CUDA | `127.0.0.1:18761` | `127.0.0.1:28765` | `http://host.docker.internal:18765` |

## 서비스 VM

- 운영 설정은 `~/safealley-deploy/runtime/compose.json`과 `~/safealley-deploy/private/service-env/backend.env`에 있습니다.
- 사용자 systemd의 `safealley-gpu-tunnel.service`와 `safealley-gpu-relay.service`가 GPU 서버 연결을 유지합니다. 전달기와 터널은 VM의 앱 네트워크에서 모델 요청을 받아 전달합니다.
- `STT_LOCAL_FALLBACK=false`, `INTENT_PREVIEW_PROVIDER=laya`, `LAYA_PREVIEW_ENABLED=true`, `JEV_PREVIEW_ENABLED=false`로 운영합니다.

```bash
systemctl --user is-active safealley-gpu-tunnel.service safealley-gpu-relay.service
python3 ~/safealley-deploy/runtime/update.py status
```

## GPU 서버

- Ollama는 시스템 단위 `ollama.service`에서 실행합니다. Whisper와 Laya는 각각 사용자 단위 `safealley-gpu-whisper.service`, `safealley-gpu-laya.service`에서 실행합니다.
- Whisper의 모델 캐시는 `/opt/ai-models/whisper/`에, 운영 API 코드와 Laya 가상환경·체크포인트는 GPU 서비스 계정의 `~/.local/share/safealley-gpu/`에 있습니다.
- FastAPI가 기대하는 Laya 가중치 SHA-256은 `f2c270e121ef0ef595c1559a4872cb33adb1120f921d8ba2ec8c29433f14e84f`입니다.

```bash
systemctl is-active ollama.service
systemctl --user is-active safealley-gpu-whisper.service safealley-gpu-laya.service
curl -fsS http://127.0.0.1:11434/api/tags
curl -fsS http://127.0.0.1:18081/health
curl -fsS http://127.0.0.1:18761/health
```

실제 요청 직후 `ollama ps`의 GPU 실행을 확인합니다. Whisper·Laya는 `device=cuda`를 반환해야 합니다. Laya의 `checkpoint_sha256`도 대조합니다.

## 배포와 복구

VM 앱은 검증한 소스 압축본과 SHA-256 파일로 갱신합니다. 모델 가중치·API 실행 자산·터널 키와 환경설정·DB 백업은 운영 자산으로 별도 관리합니다. 서버 설정을 바꾸기 전에 현재 GPU 서버 연결 설정을 보존하고, 복구할 때도 GPU 서버 분리 구성의 백업을 사용합니다.

GPU 서버 API → VM 전용 터널 → Docker 내부 전달기 → FastAPI 순으로 장애를 확인합니다. 공개 웹에서 실제 길찾기 결과와 한국어 음성 인식, Laya 조건 카드 8개까지 확인합니다.
