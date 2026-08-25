# TAEKWONDO CARE HEALTH V6 — Render 최종 배포 가이드

이 버전은 Render에 올려 실제 HTTPS 주소로 운영하기 위한 최종 배포본입니다.

## 먼저 알아둘 점

운영용 `render.yaml`은 다음 구성입니다.

- Render Web Service: Starter
- Render PostgreSQL: Basic-256mb
- Region: Singapore
- HTTPS: Render에서 자동 처리
- DB 외부 공개 접속: 차단
- 서비스와 DB는 Render 내부 네트워크로 연결

수련생 데이터가 장기간 쌓이는 서비스이므로 무료 PostgreSQL은 운영용으로 권장하지 않습니다.
무료 PostgreSQL은 30일 후 만료될 수 있으므로, `render-free-test.yaml`은 기능 확인용으로만 사용하세요.

---

# 1. GitHub에 올리기

1. GitHub에 로그인합니다.
2. 새 Repository를 만듭니다.
3. 이 압축을 푼 폴더의 파일들을 저장소 최상단에 업로드합니다.
4. `render.yaml`이 반드시 저장소 최상단에 있어야 합니다.

업로드해야 하는 핵심 파일:

- app.py
- requirements.txt
- Dockerfile
- render.yaml
- templates/
- static/ (있으면)
- .dockerignore

`.env` 파일이나 실제 비밀번호 파일은 GitHub에 올리지 마세요.

---

# 2. Render 가입 및 GitHub 연결

1. https://dashboard.render.com 에 접속합니다.
2. GitHub 계정으로 로그인하거나 GitHub를 연결합니다.
3. Dashboard에서 `New` → `Blueprint`를 선택합니다.
4. 방금 만든 GitHub Repository를 선택합니다.
5. Render가 루트의 `render.yaml`을 읽습니다.

정상이라면 두 리소스가 표시됩니다.

- `taekwondo-care-health` : 웹서비스
- `taekwondo-care-db` : PostgreSQL

---

# 3. 관리자 비밀번호 입력

Blueprint 생성 중 `TKD_ADMIN_PASSWORD` 값 입력을 요구합니다.

여기에 실제 사용할 관리자 비밀번호를 입력하세요.

권장:
- 12자 이상
- 영문 대문자 + 소문자 + 숫자 + 특수문자 조합
- 다른 사이트에서 쓰는 비밀번호 재사용 금지

예시 비밀번호는 문서에 저장하지 않는 것을 권장합니다.

관리자 아이디는 기본값:
`admin`

---

# 4. 배포

`Apply` 또는 Blueprint 생성 버튼을 누릅니다.

Render가 자동으로:

1. PostgreSQL DB 생성
2. Docker 이미지 빌드
3. Flask/Gunicorn 서버 실행
4. DB 테이블 생성
5. 관리자 계정 생성
6. `/health` 상태 검사
7. 공개 HTTPS 주소 발급

을 진행합니다.

처음 배포는 몇 분 정도 걸릴 수 있습니다.

---

# 5. 공개 HTTPS 주소 확인

배포가 성공하면 Web Service 상단에 다음과 비슷한 주소가 생깁니다.

`https://taekwondo-care-health.onrender.com`

실제 주소는 Render가 배정한 서비스 이름에 따라 달라질 수 있습니다.

이 주소를 PC, 태블릿, 휴대폰에서 열어 로그인합니다.

로그인:
- ID: `admin`
- PW: Blueprint 생성 때 입력한 `TKD_ADMIN_PASSWORD`

---

# 6. 학부모 전용 링크 확인

1. 관리자 화면에서 수련생 등록
2. 측정 저장
3. `성장 리포트`
4. 수련생 선택
5. `링크 만들기/복사`

온라인 배포가 정상이라면 공유상태가:

`외부 인터넷 공유 가능`

으로 표시되어야 합니다.

학부모 링크 예:

`https://taekwondo-care-health.onrender.com/p/긴랜덤토큰`

이 주소는 부모님 휴대폰이 도장 Wi-Fi가 아니어도 LTE/5G/집 Wi-Fi에서 열립니다.

---

# 7. 카카오톡 테스트

반드시 관리자 본인 휴대폰에서 먼저 테스트하세요.

1. 링크 복사
2. 카카오톡 '나와의 채팅'에 전송
3. 휴대폰 Wi-Fi를 끄고 LTE/5G 상태로 변경
4. 링크 클릭
5. 해당 수련생 리포트가 열리는지 확인

LTE/5G에서도 열리면 외부 공유가 정상입니다.

---

# 8. 자체 도메인 연결 (선택)

예:
`https://care.example.com`

Render:
1. Web Service 선택
2. Settings
3. Custom Domains
4. Add Custom Domain
5. 원하는 도메인 입력

도메인 업체:
1. DNS 관리
2. Render가 안내하는 DNS/CNAME 값 등록

다시 Render에서 Verify를 누릅니다.

정상 연결되면 HTTPS 인증서가 자동 적용됩니다.

---

# 9. 중요한 데이터 운영 원칙

수련생 정보는 장기간 보관해야 하므로:

- 무료 PostgreSQL을 운영용으로 사용하지 않기
- 프로그램의 JSON 백업을 정기적으로 다운로드
- Render DB의 백업/PITR 설정 확인
- 관리자 비밀번호 공유 최소화
- 학부모 링크 노출 시 즉시 재발급
- 생년월일 등 필요하지 않은 개인정보는 가급적 저장하지 않기

---

# 10. 무료 테스트만 하고 싶을 때

`render-free-test.yaml`을 사용할 수 있습니다.

주의:
- 무료 Web Service는 일정 시간 사용하지 않으면 잠들 수 있습니다.
- 첫 접속이 느릴 수 있습니다.
- 무료 PostgreSQL은 30일 후 만료됩니다.
- 실제 수련생 데이터를 장기 보관하면 안 됩니다.

운영 전 테스트용으로만 사용하세요.

---

# 배포 성공 판별 기준

다음 6개가 모두 되면 완료입니다.

[ ] Render Web Service가 Live
[ ] PostgreSQL이 Available
[ ] `https://...onrender.com/health` 접속 시 ok 표시
[ ] 관리자 로그인 성공
[ ] 수련생 등록 후 새로고침해도 데이터 유지
[ ] 휴대폰 LTE/5G에서 학부모 전용 링크 열림

이 6개가 모두 통과하면 실제 온라인 운영이 가능한 상태입니다.
