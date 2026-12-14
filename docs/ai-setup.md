# 서버 AI 연결과 복구

서비스 VM은 Nginx·FastAPI·PostGIS·날씨 배치를 실행합니다. FastAPI의 모델 요청은 Docker 내부 전달기와 VM 전용 SSH 터널을 거쳐 별도 GPU 서버로 전달됩니다. 터널과 추론 서비스는 systemd로 관리합니다. [구성도](assets/service-architecture.svg) · [전환 검증](vm-gpu-deployment-2026-12-14.md)

VM 앱의 소스 압축본과 GPU 추론 서버의 실행 자산을 따로 관리합니다. 새 VM이나 GPU 서버를 준비할 때는 모델 API, systemd 설정, VM 전용 SSH 터널과 Docker 내부 전달기를 별도로 준비합니다.

## 모델과 실제 연결

| 기능 | GPU 실행기 | GPU 서버 루프백 | VM SSH 루프백 | VM 백엔드 주소 |
| --- | --- | --- | --- | --- |
| 최종 요청 해석 | Ollama `gemma4:e4b-it-q8_0` | `127.0.0.1:11434` | `127.0.0.1:21441` | `http://host.docker.internal:11441` |
| 음성 입력 | faster-whisper `small`, CUDA INT8 FP16 | `127.0.0.1:18081` | `127.0.0.1:21442` | `http://host.docker.internal:11442` |
| 조건 미리보기 | PyTorch CUDA `Laya4_best3300` | `127.0.0.1:18761` | `127.0.0.1:28765` | `http://host.docker.internal:18765` |

VM의 `private/service-env/backend.env`에 운영 설정을 둡니다.

```dotenv
OLLAMA_BASE_URL=http://host.docker.internal:11441
OLLAMA_MODEL=gemma4:e4b-it-q8_0
STT_REMOTE_URL=http://host.docker.internal:11442
STT_LOCAL_FALLBACK=false
INTENT_PREVIEW_PROVIDER=laya
LAYA_PREVIEW_ENABLED=true
LAYA_PREVIEW_URL=http://host.docker.internal:18765
LAYA_CHECKPOINT_SHA256=f2c270e121ef0ef595c1559a4872cb33adb1120f921d8ba2ec8c29433f14e84f
JEV_PREVIEW_ENABLED=false
```

전달기는 Docker의 호스트 게이트웨이 주소에 바인딩하고 안전골목 앱 네트워크의 CIDR을 허용합니다. 게이트웨이·CIDR은 컨테이너의 `host.docker.internal` 이름 해석 결과와 Docker 네트워크에서 확인합니다. VM 전용 키는 셸 실행을 막고 GPU 서버의 루프백 포트 3개를 목적지로 허용합니다. GPU 서버 호스트 키는 전용 known_hosts에 고정합니다. 서버 접속 설정과 키는 운영 환경에서 관리합니다.

## 서비스 위치와 상태 확인

| 위치 | systemd 단위 | 실행 자산 |
| --- | --- | --- |
| GPU 서버 | 시스템 `ollama.service` | 기존 Ollama 모델 데이터 |
| GPU 서버 | 사용자 `safealley-gpu-whisper.service` | `/opt/ai-models/whisper/`의 기존 가상환경·CUDA 라이브러리·모델 캐시와 배포한 API 코드 |
| GPU 서버 | 사용자 `safealley-gpu-laya.service` | 전용 PyTorch CUDA 가상환경, Laya API·질문 설정, 검증한 4차 체크포인트 |
| VM | 사용자 `safealley-gpu-tunnel.service`, `safealley-gpu-relay.service` | 전용 SSH 키·서버 지문·Docker 내부 전달기 설정 |

GPU 서버의 API 실행 자산은 서비스 계정의 `~/.local/share/safealley-gpu/`, VM 전달기 코드는 `~/.local/share/safealley-gpu-link/`에 있습니다. Laya 가중치·토크나이저·모델 설정과 두 API 실행 코드, 가상환경 의존성, systemd 설정을 운영 백업 대상으로 관리합니다. 두 서버 모두 사용자 단위의 자동 시작과 `Linger=yes`를 확인했습니다.

GPU 서버에서 모델과 API를 확인합니다.

```bash
systemctl is-active ollama.service
systemctl --user is-active safealley-gpu-whisper.service safealley-gpu-laya.service
curl -fsS http://127.0.0.1:11434/api/tags
curl -fsS http://127.0.0.1:18081/health
curl -fsS http://127.0.0.1:18761/health
```

Gemma 요청 직후 `ollama ps`의 PROCESSOR를 확인합니다. Whisper는 `device=cuda`, Laya는 `device=cuda`와 위 체크포인트 해시가 응답해야 합니다.

VM에서 터널과 전달기를 확인합니다.

```bash
systemctl --user is-active safealley-gpu-tunnel.service safealley-gpu-relay.service
python3 ~/safealley-deploy/runtime/update.py status
```

1. GPU 서버에서 세 API를 확인한 뒤 VM의 SSH 루프백, Docker 전달기, 백엔드 컨테이너 순으로 같은 주소 매핑을 점검합니다.
2. 공개 웹에서 자연어 길찾기, 한국어 받아쓰기, Laya 조건 카드 8개를 각각 확인합니다.
3. 모델 주소나 해시를 변경할 때는 `backend.env`를 백업하고 고정 `runtime/compose.json`으로 백엔드만 재생성합니다. 복구에는 백업 설정을 적용한 뒤 동일한 검증을 수행합니다. [VM 배포](../deployment/README.md)

신규 VM 설치와 운영 VM 갱신 절차는 [서버 배포](../deployment/README.md)에서 확인합니다. 서버에 복사해 사용하는 점검 절차는 [분리형 서버 운영 안내](../deployment/server-operations.md)에 있습니다.
