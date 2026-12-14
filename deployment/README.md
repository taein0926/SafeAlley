# 서버 배포

Git push는 저장소의 소스를 갱신합니다. 운영 VM에 적용된 배포 소스 커밋은 `runtime/state.json`에서 확인하고, 운영 환경설정은 VM과 GPU 서버에서 각각 관리합니다.
비밀번호·API 키·SSH 개인키·DB 백업은 저장소와 소스 압축본에 넣지 않습니다.

## 서버 AI 구성

서비스 VM은 웹·FastAPI·PostGIS·날씨 배치를 실행합니다. 별도 GPU 서버의 Ollama `gemma4:e2b`, Whisper `small`, Laya 4차 `Laya4_best3300`이 추론을 처리합니다. 두 서버는 VM 전용 SSH 터널로 연결하며 systemd에서 모델 서비스와 터널을 유지합니다.

VM 앱 배포에는 고정 `runtime/compose.json`과 `runtime/update.py`를 사용합니다. [연결 포트와 복구](../docs/ai-setup.md) · [2026-12-14 전환 검증](../docs/vm-gpu-deployment-2026-12-14.md)

## VM 웹 접속·관리자 SSH

웹 주소는 `https://ltmetric-pms.synology.me:21802/`입니다.
관리자 SSH는 아래 계정·포트를 사용합니다. 서버에서 허용한 관리자 비밀번호 또는 등록된 관리자 키와 검증한 서버 지문이 필요합니다.
비밀번호·개인키·known_hosts·실제 연결 설정은 저장소에 넣지 않습니다.

```powershell
ssh -o StrictHostKeyChecking=yes -p 22203 ltmetric@ltmetric-pms.synology.me
```

위 명령에서 비밀번호를 요청하면 터미널에 직접 입력합니다. 입력 문자는 표시되지 않습니다.
비밀번호를 명령 인수·스크립트·문서·로그에 저장하지 않습니다.
`BatchMode=yes`로 실행한 키 전용 자동 접속은 비밀번호를 요청하지 않으므로 일반 SSH 접속과 구분합니다.

관리자 SSH는 셸과 파일 전송에 사용합니다. VM에서 시작하는 모델 터널은 셸 실행 권한이 없는 전용 키로 GPU 서버의 추론 포트에 연결합니다.

## 현재 요청 경로와 설정

```text
브라우저 HTTPS :21802 → VM :8081 → frontend Nginx :80 (TLS)
                                  └→ backend(FastAPI) → PostGIS
                                                    → 전달기 + SSH → GPU 서버 Gemma :11434
                                                    → 전달기 + SSH → GPU 서버 Whisper :18081
                                                    → 전달기 + SSH → GPU 서버 Laya :18761
                      weather 배치 → KMA/KASI → PostGIS
브라우저 → 외부 OSM 타일 (직접 요청)
```

- 현재 VM은 `0.0.0.0:8081 → frontend:80`에서 HTTPS를 받습니다. backend/DB는 호스트에 공개하지 않습니다.
  신규 VM 템플릿의 `127.0.0.1:8080`은 현재 운영 포트와 다릅니다.
- 자체 서명 인증서·개인키·Nginx 설정은 `private/tls-f6b47f3/`에서 보존합니다.
  HTTP 요청은 Nginx error 497 처리로 HTTPS 주소로 이동합니다. 서버 인증서를 확인한 뒤
  브라우저 예외 접속 또는 신뢰 등록 후 실제 마이크 권한을 확인합니다.
  보관된 인증서 만료 기록은 2027-10-20 UTC이며 실제 인증서로 재확인합니다.
- 모델 API는 GPU 서버의 루프백에 바인딩합니다. VM 전달기는 앱 Docker 네트워크에서만 요청을 받아 SSH 루프백 포트로 전달합니다.
- FastAPI는 `host.docker.internal`의 Gemma `:11441`, Whisper `:11442`, Laya `:18765`를 사용합니다. 실제 모델 설정과 DB·날씨 키는 VM `private/service-env/`에 둡니다.
- Whisper는 CUDA INT8 FP16으로 실행합니다. `STT_LOCAL_FALLBACK=false`에서는 연결 장애를 앱 오류로 전달합니다.
- 로컬 Compose와 단일 GPU 서버 템플릿은 별도 설치에 사용합니다. 모델 포트 매핑과 systemd 단위는 [AI 연결과 복구](../docs/ai-setup.md)를 참고하세요.

### 입력 중 요구사항 분석

Laya는 GPU 서버에서 PyTorch CUDA로 `Laya4_best3300`을 실행합니다. 운영 VM은 `INTENT_PREVIEW_PROVIDER=laya`, `LAYA_PREVIEW_ENABLED=true`, `JEV_PREVIEW_ENABLED=false`를 사용합니다. 가중치와 실행 환경은 별도 이관 자산입니다.

상태 API `/api/agent/intent-preview/status`의 세 true와 실제 POST 응답의
`model=laya-f2c270e121ef`·8개 카드 판정을 확인합니다. 모델이 늦게 준비되면 화면이
5초 간격으로 상태를 재확인하고 준비 후 현재 입력을 분석합니다. 화면 종료 시 재확인을 중단합니다.
Laya 실패 시 유료 Jev 자동 fallback은 없습니다.
[Laya 계약·검증](../docs/laya-preview-provider.md)을 따릅니다.

VM Docker CLI가 기존 Buildx/Compose를 못 찾으면 데몬 재시작 전에 client plugin 경로를 확인합니다.
현재 구성의 `cliPluginsExtraDirs`는 `/usr/libexec/docker/cli-plugins`를 가리킵니다.

### 2026-11-03 VM 배포 확인

당시 전달본 게시 커밋 `6412bdf`의 압축파일을 적용해 VM 실행 소스가 `f9b09e2`에서
`e2f16a5`로 바뀌었습니다. DB 스키마 `0016`, DB 컨테이너·볼륨·공간 데이터 건수,
비공개 파일 8개·환경변수·이미지 외 실행 설정이 배포 전과 일치했습니다.
실제 Gemma 경로 검색·Laya 분석과 날씨·모델 연결을 확인했습니다.
[상세 기록과 검증 범위](../docs/vm-deployment-2026-11-03.md)를 따릅니다.
이후 문서 수정·압축본 갱신은 이 배포 기록과 별개이며 실제 버전은 runtime/state.json으로 확인합니다.

### 현재 VM의 한 명령 업데이트

```text
~/safealley-deploy/
  runtime/    compose.json, update.py, state.json, database/init/
  private/    service-env/, build-args.json, TLS, DB/설정 복구 백업
  packages/   현재·직전 소스 tar.gz와 체크섬
```

네 컨테이너의 Compose 기준 경로는 항상 `runtime`입니다. 소스는 임시 폴더에서 빌드하고
성공/실패 후 제거합니다. 실행 코드는 이미지 안에 있으며 소스를 보려면 압축본을 해제합니다.
업데이트 도구는 `deployment/vm_update.py`를 서버 `runtime/update.py`에 설치한 것입니다.
앱 이미지 이름은 `safealley-release/<서비스명>:YYYYMMDD-HHMMSS-<커밋 앞 7자리>`입니다.
일시는 이미지 배포 체크포인트의 한국 시간(KST)이며, 예시는
`safealley-release/backend:20261020-144545-9babb6f`입니다.
변경 없이 재사용하는 서비스 이미지는 기존 배포 일시·커밋을 유지합니다.
같은 태그가 이미 있으면 덮어쓰지 않고 중단합니다. 현재·직전 구분은 운영/복구 Compose 설정으로
관리하므로 별도의 `rollback-*` 별칭은 필요하지 않습니다.
DB는 `safealley-release/database:postgres17-postgis3.5`로 표시합니다. 원본
`postgis/postgis:17-3.5`와 동일한 이미지이며, 운영/복구 설정은 이 이름에 원본 manifest digest를
붙여 고정합니다. DB는 앱 배포마다 재빌드하거나 날짜 태그를 바꾸지 않습니다.
이미지·태그는 프로그램 참조이며 실제 DB 데이터 볼륨이나 DB dump가 아닙니다.
GitLab 자동 배포나 로컬 commit 자동 push는 구성하지 않습니다.
서버 도구는 Python 3.10+와 raw env_file을 지원하는 Docker Compose가 필요하며 현재 VM은
Compose 5.6.0에서 검증했습니다. 기존 runtime 환경을 채택한 업데이트용 도구이지 빈 서버 설치 프로그램은 아닙니다.

노트북에서 커밋을 고정해 만든 tar.gz와 `.sha256`을 함께 업로드합니다.

```powershell
scp -P 22203 "새배포파일.tar.gz" "새배포파일.tar.gz.sha256" ltmetric@ltmetric-pms.synology.me:/home/ltmetric/safealley-deploy/packages/
```

VM에서 실제 업로드한 파일명을 지정합니다.

```bash
python3 ~/safealley-deploy/runtime/update.py update --archive ~/safealley-deploy/packages/새배포파일.tar.gz
python3 ~/safealley-deploy/runtime/update.py status
```

도구는 체크섬·manifest·파일 경로 검증 → DB 백업·검증 → 변경된 backend/frontend/weather
이미지 빌드 → Nginx TLS 설정 검사 → 앱 컨테이너 교체 → HTTPS/API/정적 파일과 GPU 모델 연결을 확인합니다.
일반 앱 업데이트는 database 컨테이너·데이터 볼륨·외부 포트·모델 터널·GPU 서비스를 보존합니다.
같은 커밋은 검증과 이미지 정리만 하고 빌드·교체하지 않습니다.
`--rebuild`는 동일 버전의 재빌드·교체를 명시적으로 요청합니다.

빌드 실패는 기존 컨테이너를 교체하지 않습니다. 교체 후 검사 실패는 DB revision이 그대로인
경우에만 이전 앱 이미지를 복구합니다. migration 변경 배포에서 교체가 시작된 뒤 실패하면
부분 적용 가능성 때문에 자동 앱 롤백도 중단합니다. DB 자동 복원·downgrade·볼륨 삭제는 하지 않습니다.
실패 로그·DB dump는 `private/updates/`에 보관합니다. 출력에 비밀번호나 키를 표시하지 않습니다.
`runtime/pending.json`이 남으면 다음 업데이트를 차단합니다. 파일을 임의 삭제하지 말고 실패 원인을 확인합니다.

기존 migration 변경/삭제는 거절합니다. 새 migration은 검토 후 `--allow-migration`을 명시해야 합니다.
DB가 변경된 뒤 실패하면 자동 앱 롤백도 중단합니다. 해당 백업과 schema 호환성을 별도 검토하세요.
`docker-compose.yml`, DB 초기화 파일, `frontend/nginx.conf`가 바뀐 압축본은 고정 운영 설정과의
의미상 병합이 필요하므로 기본적으로 자동 배포를 거절합니다. 이는 새 포트/설정이 운영 환경을 덮어쓰지 않게 하는 안전장치입니다.
검토된 예외는 tools 전용 pipeline의 `OSM_SAFETY_SCORE_MODE` 기본값을 `demo`에서 `uniform`으로
바꾼 정확한 Compose 파일 해시 쌍뿐입니다. 운영 구성에 database/backend/weather/frontend 네 서비스만
있을 때만 허용하며, 새 Compose를 운영 설정에 합치거나 pipeline을 실행하지 않습니다.
다른 Compose 변경·Nginx 변경·DB 초기화 변경은 계속 차단합니다. 이 보완이 설치되지 않은 기존
업데이터는 해당 변경도 거절하므로 운영 설정 검토 후 업데이트 도구부터 별도로 설치해야 합니다.

최근 앱 업데이트를 되돌릴 때(해당 DB revision이 유지된 경우만):

```bash
python3 ~/safealley-deploy/runtime/update.py rollback
```

운영 환경변수는 `private/service-env/backend.env`, `weather.env`, `database.env` 등입니다.
최초 전환 시 기존 실제 값을 복사했으며 Compose의 raw env_file 방식으로 해석합니다.
키 값을 문서·명령 인수·Git에 쓰지 않습니다. 일반 업데이트는 이 파일을 변경하지 않습니다.
프론트 빌드 설정은 `private/build-args.json`입니다. VITE_*는 브라우저에 공개됩니다.
운영 설정을 수정할 때는 관련 서비스를 `runtime/compose.json` 기준으로 재생성하고 다시 검증합니다.

새 커밋 배포 성공 후 updater가 관리하는 packages는 현재·직전 버전만 유지합니다.
완료된 업데이트 체크포인트는 최근 2개를 유지하며, 최초 전환 백업·기존 수동 백업·실패 기록은
자동으로 삭제하지 않습니다. Docker 전체 prune은 수행하지 않습니다.
현재·직전 이미지가 복구에 필요하므로 수동으로 지우지 마세요.
배포 성공 후(동일 커밋 확인·재빌드 포함) 오래된 SafeAlley 이미지를 자동 정리합니다.
현재 운영 설정과 직전 복구 체크포인트의 이미지를 모두 보존하며, 실행·중지 상태를 포함한
모든 컨테이너가 사용하는 이미지와 다른 프로젝트 태그/digest를 공유하는 이미지는 제외합니다.
명시적으로 등록된 SafeAlley 저장소의 참조만 `docker image rm --no-prune`으로 제거합니다.
이미지 ID 강제 삭제·Docker 전체 prune·볼륨/빌드 캐시 삭제는 하지 않습니다.
출처를 확인할 수 없는 무태그 이미지나 미등록 저장소는 자동 삭제하지 않습니다.
정리 전 참조를 다시 확인하며 복구 설정 누락·미완료 배포·삭제 오류가 있으면 정리를 중단합니다.
정리 실패 때문에 정상 배포를 롤백하지 않으며 경고를 출력합니다.
정리 기록은 현재 `private/updates/<체크포인트>/image-cleanup-*.json`에 저장합니다.
예전 수동 백업 기록이 남아 있어도 이미지 보존 대상은 현재·직전 복구와 컨테이너 참조 기준입니다.
빌드 캐시와 공유 레이어 때문에 표시된 이미지 크기 합계가 실제 회수 용량과 같지는 않습니다.

수동 확인·정리는 다음과 같습니다(서비스 재시작 없음).

```bash
python3 ~/safealley-deploy/runtime/update.py clean-images --dry-run
python3 ~/safealley-deploy/runtime/update.py clean-images
```

업데이터 코드 자체는 자동 교체하지 않습니다. 이 정책이 들어간 `deployment/vm_update.py`를
서버의 `runtime/update.py`에 설치한 이후부터 자동 정리가 적용됩니다.
status/update는 운영 설정을 임의로 최신 기본값으로 바꾸지 않습니다.

신규 서버 설치 순서는 빌드 → 빈 DB → 승인된 공간 백업 복원 → migration → 히트맵 → 앱 시작입니다.
현재 VM의 `update`는 신규 설치/DB 복원 명령이 아닙니다. head는 0016입니다.
`adopt`/`finalize`는 기존 릴리스 구조를 최초 한 번 전환하는 관리자 명령이며 매 배포마다 실행하지 않습니다.
컨테이너는 running/healthy라도 실제 장소·경로·날씨·마이크까지 자동 검증됐다는 뜻은 아닙니다.
업데이트 후 브라우저에서 실제 문장 해석, 음성 인식, 조건 미리보기를 확인합니다. 모델 상태 확인 API는 연결과 준비 상태를 점검하는 데 사용합니다.

## 이전 GPU 구성과 별도 설치 대안

이 절은 개발 환경과 별도 설치에서 사용하는 구성입니다.
루트 Compose·VM override·단일 GPU 템플릿의 기본 모델 `gemma4:26b`는 유지합니다.
과거 PC AI override는 `gemma4:e2b-it-qat`와 CPU Whisper·Laya를 명시합니다. [PC 시험 기록](pc_ai/README.md)

### 이전 노트북 개발 환경에서 GPU 음성 사용

로컬 Docker는 기본적으로 CPU 음성 인식을 사용합니다. 승인된 GPU 서버에 Whisper가
설치되어 있다면, 노트북 사용자 전용 SSH 키를 GPU 서버의 Whisper 포트에만 허용하고
로컬에서 사용할 때만 `deployment/local-gpu-stt-tunnel.ps1`을 실행해
`127.0.0.1:11436` 터널을 엽니다. 서버 접속에는 노트북 터널이 필요하지 않습니다.
키와 서버 지문은 사용자 `.ssh`에 두고 저장소에 넣지 않습니다. 로컬 비공개 `.env`에는
`STT_REMOTE_URL=http://host.docker.internal:11436`을 설정합니다. GPU 연결이 끊기면
이 로컬 구성에서는 Docker 백엔드의 CPU Whisper로 대체됩니다. 터널이 살아 있는지는
`http://127.0.0.1:11436/health`로, 실제 음성 응답의 `device`가 `cuda`인지로 확인합니다.

### 단일 GPU 서버 대안

deployment/compose.yml은 GPU Ollama 컨테이너까지 같은 프로젝트에 구성하는 별도 설치 방식입니다.
deployment/manage.py는 이 Compose와 deployment/.env를 사용하고 프로젝트 이름은 safealley-deploy입니다.
Linux NVIDIA 드라이버/Container Toolkit, Docker Compose, Python 3.10+가 필요합니다.
서버에 이미 Ollama가 있다면 위 분리 방식과 이 대안을 구분해 운영자가 결정합니다.

```bash
cp deployment/.env.example deployment/.env
chmod 600 deployment/.env
# 편집기로 서버용 비밀 설정을 작성합니다.
python3 deployment/manage.py check
python3 deployment/manage.py build
python3 deployment/manage.py database
python3 deployment/manage.py restore --file /approved-transfer/safealley.dump --confirm safealley-deploy
python3 deployment/manage.py migrate
python3 deployment/manage.py models
python3 deployment/manage.py heatmap
python3 deployment/manage.py start
python3 deployment/manage.py verify
```

approved-transfer 경로는 실제 승인된 백업으로 바꿉니다.
체크섬/빈 DB/앱 정지 검사를 통과해야 복원하며 --clean으로 삭제하지 않습니다.
POSTGRES_PASSWORD는 24자 이상 새 임의값, OLLAMA_IMAGE는 운영자가 승인한 고정 tag/digest를 사용합니다.
대안 설정도 기본 모델은 `gemma4:26b`입니다. 구성에 따라 Ollama 주소·실행 위치만 다르며,
다른 모델이 필요하면 `OLLAMA_MODEL`로 명시합니다. 기존 VM의 비공개 환경설정은 변경하지 않습니다.
models는 모델 준비 단계이며 서비스 시작만으로 모델이 자동 준비되지는 않습니다.

## 전달·백업

소스 전달본은 `deployment/package.py`가 지정한 출력 경로에 만듭니다.
GitHub·GitLab 루트의 `SafeAlley-deploy.tar.gz`와 `.sha256`은 교체 가능한 최신 전달본이며,
`output/deployment/`의 커밋명별 파일은 로컬 보관용입니다. 실제 서버 적용 커밋은
현재 VM의 `runtime/state.json`과 보관한 압축본 내부 `release.json`으로 확인합니다.
소스 tar.gz, 비공개 DB dump+체크섬, 서버 비공개 .env를 구분합니다.
소스 압축본은 VM 앱을 빌드·갱신하는 전달본입니다. 운영 환경에는 기존 또는 복원한 PostGIS 데이터와 GPU 서버의 모델 API, VM 전용 SSH 터널 및 Docker 내부 전달기가 별도로 필요합니다. 가중치·비공개 설정·DB 백업·GPU 실행 환경은 운영 자산으로 관리합니다.

```powershell
# uv가 설치된 Windows 개발 PC에서 필요한 경우만. 기존 대상은 덮어쓰지 않습니다.
$releaseCommit = (git rev-parse --short HEAD).Trim()
uv run --python 3.12 --no-project python deployment/package.py --ref HEAD --output "output/deployment/SafeAlley-main-$releaseCommit.tar.gz"
# 검증 후 GitHub·GitLab 전달본을 교체할 때는 압축본과 .sha256을 함께 갱신합니다.
uv run --python 3.12 --no-project python deployment/manage.py backup --source-local --exclude-feedback --file output/private-transfer/safealley.dump
```

package.py는 커밋된 Git 파일만 포함합니다. 미커밋 변경은 배포되지 않으며
`--ref`로 소스 커밋을 고정합니다. release.json의 base_commit/파일별 체크섬과
아카이브 체크섬을 확인합니다. .env.example과 NOTICE.md는 포함하고 실제 .env·DB·모델은 제외합니다.
추천/선택 기록 제외는 개발 이관용 선택사항이며
정식 운영 전체 백업에서는 --exclude-feedback을 사용하지 않습니다.
DB dump는 암호화되지 않으므로 별도 접근권한/전송 보호가 필요합니다.

현재 VM 갱신은 위 `runtime/update.py update`를 사용합니다. 템플릿 Compose를 현재 VM에
직접 덮어쓰거나 과거 `main-*` 폴더의 명령으로 재생성하지 않습니다.
HTTPS 구성은 소스 Nginx 기본 파일과 별도이며 고정 runtime 설정에 항상 포함됩니다.
전달본 게시 커밋은 Git에 압축본을 올린 커밋입니다. 내부 `release.json`의 `base_commit`은 압축본을 만든 배포 소스 커밋입니다.

frontend 이미지 빌드는 공개 정적 파일의 권한을 디렉터리 755/파일 644로 정규화합니다.
서버의 제한적인 umask로 추출된 이미지도 Nginx worker가 읽을 수 있어야 합니다.
운영 검증에는 `frontend/tests/welcome-intro.e2e.cjs`도 포함해 첫 안내창의 로고 8개를
실제로 디코딩하는지 확인합니다. `/healthz` 성공만으로 이미지 접근 권한은 검증되지 않습니다.
이 UI 테스트는 소스·브라우저가 준비된 별도 테스트 환경에서 실행합니다. VM status의
진입 JS/CSS 점검은 로고 디코딩·사용자 마이크·실제 길찾기 전체 검증의 대체가 아닙니다.

## 검증·운영

[전체 테스트](../docs/testing.md), [배포 점검](../docs/deployment-checklist.md)을 따릅니다.
실제 요청에서 모델 응답, 음성 변환, SSH 전달과 HTTPS를 별도로 검증합니다.
GPU 서버의 `ollama ps`와 대상 DB·migration·정밀 시설 좌표·타일·날씨를 확인합니다.
proxy는 스트림 buffering off, query 읽기 timeout 660초, 음성 업로드 8MB·음성 proxy 읽기 timeout 180초를 유지합니다.
녹음 길이는 backend 기준 30초이며 브라우저는 29초에 자동 중지합니다. 180초는 녹음 길이가 아닙니다.
마이크는 localhost 개발 또는 HTTPS에서 사용합니다.

정지/백업/이전 이미지 보관과 복원 연습을 수행합니다. down -v로 볼륨을 지우지 않습니다.
앱 이미지 롤백은 DB migration 롤백이 아니며 기존 운영 DB를 자동 downgrade/교체하지 않습니다.
