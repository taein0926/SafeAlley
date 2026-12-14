# 서비스 구성도

[편집용 SVG](service-architecture.svg)는 웹·API·DB를 실행하는 VM과 Gemma·Whisper·Laya 4차를 실행하는 별도 GPU 서버를 보여줍니다. 두 서버는 VM 전용 SSH 터널로 연결합니다. 구성 요소의 역할과 실제 포트는 [아키텍처](../architecture.md)와 [서버 AI 연결](../ai-setup.md)에 기록합니다.
