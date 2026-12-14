# 문장 입력의 음성 입력

마이크 버튼으로 녹음한 음성을 VM의 FastAPI가 받아 GPU 서버의 Whisper `small`에 전달한다.
문장 해석·경로 탐색·실시간 조건 분석 서비스와 별개의 입력 보조 기능이다.

## 사용 흐름

마이크 버튼 → 권한 허용 → 녹음 → 같은 버튼으로 중지·변환 →
입력 내용 확인·수정 → 길찾기.

최대 30초·8MB, 인식 결과는 최대 500자다. 브라우저는 29초에 자동 중지한다.
변환 후 길찾기를 자동 실행하지 않는다. 변환 도중 사용자가 수정한 입력은
보존하며 인식 결과를 따로 안내한다.
권한 확인·변환 중에는 중복 클릭을 막고, 입력 모드 전환·검색창 접기·
페이지 이탈 시 마이크를 해제한다.

변환 취소는 브라우저의 결과 적용을 중단한다. 이미 시작한 서버 추론은
완료될 수 있으며 그동안 추가 변환은 503으로 거절한다.

## 실행 구조

운영 요청은 브라우저 → VM FastAPI → Docker 내부 전달기 `host.docker.internal:11442` →
VM 전용 SSH 터널 → GPU 서버의 Whisper `127.0.0.1:18081` 순서로 처리한다.
Whisper는 `STT_MODEL=small`, `STT_DEVICE=cuda`에서 CUDA INT8 FP16을 사용하고 동시 추론은 한 건으로 제한한다.
`STT_LOCAL_FALLBACK=false`일 때 모델 연결에 실패하면 “음성 인식 서비스에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요.”라는 메시지를 반환한다. [서버 AI 연결](ai-setup.md)

GPU 실행기는 [gpu_stt_server.py](../backend/app/services/gpu_stt_server.py),
FastAPI 중계·선택형 대체 구현은 [speech_service.py](../backend/app/services/speech_service.py)에 있다.
GPU 서버에서 `HF_HUB_OFFLINE=1`과 기존 모델 캐시를 사용한다. 모델 파일은 별도 보관한다.
로컬 실행 예시는 [PC AI 개발 기록](../deployment/pc_ai/README.md)을 참고한다.

`POST /api/speech/transcribe`는 raw audio body를 받고
`text / language / model / device / duration_s / latency_ms`를 반환한다.
운영 응답은 `model=small`, `device=cuda`다. 적용된 `STT_REMOTE_URL`과 GPU 서버의 `/health`에서 실행 위치를 대조한다.
`latency_ms`는 Whisper 내부의 디코딩·추론 시간이다. 브라우저와 VM·GPU 서버 사이 전송 시간은 별도로 측정한다.

- 지원 형식: WebM, Ogg, WAV, MP4.
- 413: 크기·길이 초과.
- 415: 미지원 형식.
- 422: 무음·손상·빈 음성 등.
- 503: 모델 오류 또는 다른 변환 진행 중.

## 개인정보·제한

사용자가 누를 때만 마이크 권한을 요청한다. 음성은 SafeAlley 백엔드와 비공개 터널을 거쳐 GPU 서버의 Whisper로 전달된다.
앱은 음성과 STT 텍스트를
파일·DB·로그에 저장하지 않고 Nginx 음성 요청 버퍼링도 비활성화한다.
이후 길찾기나 실시간 조건 분석에 전달되는 문장은 각 서비스의 정책을 따른다.

localhost는 개발에 사용할 수 있지만 다른 컴퓨터에서 마이크를 쓰려면
HTTPS가 필요하다. 공개 서비스에서는 인증·요청 제한·디코더 자원 제한을
추가 검토해야 한다. 현재의 크기 제한과 직렬 추론만으로 전체 부하가 제어되지는 않는다.

현재 VM은 `https://ltmetric-pms.synology.me:21802/`에서 자체 서명 인증서를 사용한다.
신뢰 등록 전에는 브라우저가 인증서 경고를 표시할 수 있다. 본인 서버 인증서임을 확인한 뒤
예외 접속 또는 신뢰 등록 후 마이크 권한을 허용하고 실제 녹음을 확인한다.
HTTPS API 응답만으로 브라우저 마이크 사용 가능 여부를 단정하지 않는다.

브라우저 개발자 도구에서 실제 마이크 요청을 확인하는 절차는 [테스트 안내](testing.md)에 있다. GPU 전환 당시에는 합성 음성으로 공개 웹 API부터 받아쓰기까지 확인했다. [실제 검증 기록](vm-gpu-deployment-2026-12-14.md)
