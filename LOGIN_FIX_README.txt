TAEKWONDO CARE HEALTH V5.1 — 로그인 수정판

로그인 오류 수정
- 로컬 HTTP 실행 시 HTTPS 전용 쿠키 때문에 로그인 직후 다시 로그인 화면으로 돌아가던 문제 수정
- 온라인 HTTPS 배포 시에는 TKD_COOKIE_SECURE=1을 사용하면 보안 쿠키 유지
- 관리자 비밀번호 초기화 도구 추가

로컬 실행
1. start_windows.bat 더블클릭
2. 브라우저에서 http://127.0.0.1:5000 접속
3. 기본 아이디: admin
4. 기본 비밀번호: change-me-1234

그래도 로그인 안 될 때
- reset_admin_password_windows.bat 실행
- 새 admin 비밀번호를 10자 이상으로 입력
- 다시 http://127.0.0.1:5000 접속

온라인 배포
- Render/Railway에서는 TKD_COOKIE_SECURE=1 권장
- 배포 환경변수 TKD_ADMIN_PASSWORD를 설정했다면 기본 비밀번호가 아니라 그 값으로 로그인해야 합니다.
