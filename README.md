# 부동산 정책 시스템 V2.0 설치

1. https://github.com/new 에서 공개 저장소 `realestate-policy` 생성 (main 브랜치). ZIP을 풀고 내부 파일 전체를 업로드한다. 숨김 폴더 `.github/workflows/policy.yml`도 반드시 포함한다. GitHub Desktop 또는 git 사용 권장.
2. Settings → Pages → Build and deployment → Source: GitHub Actions 선택. Actions 권한에서 워크플로 실행 및 저장소 쓰기가 허용되어야 한다. 브랜치 보호 규칙이 봇 push를 차단하면 배포 실패하므로 관리자와 승인 PR 방식으로 조정한다.
3. Actions → Policy monitor and publish → Run workflow → main 실행. 성공 후 Pages 주소 확인: https://<계정>.github.io/realestate-policy/ (예시 주소, 실제 주소 아님).
4. 위 주소의 policy.json 열기. tistory.txt 안의 `value="policy.json"`을 실제 HTTPS JSON 주소로 변경한 후 티스토리 HTML 모드에 삽입한다. 외부 fetch 및 script 실행 허용 여부는 실제 게시 후 확인한다. 기존 계산기와는 PolicyDB.load(url, fallback), PolicyDB.select(data,key,scope,date)로 연결한다. 결과 null이면 계산 중단 또는 공고 직접 입력. fallback 상태면 최신 여부 미확인 표시. 자동 적용은 검증된 범위와 시행일이 일치할 때만 가능하다.
5. 공식 원문 확인 후 candidates.json에 승인된 규칙을 넣고 commit한다. 매일 08:17 KST 예정 및 수동 실행/관련 파일 push 때 검증·배포한다. 스케줄 지연 가능. 공개 저장소의 표준 GitHub-hosted runner와 Pages를 사용하는 무료 운영 구조이며 서비스 한도·약관은 계정에서 확인한다. 개인정보·API 비밀키는 공개 저장소에 올리지 않는다.

## 검증 범위
monitor.py는 공식 기관 홈페이지 응답 해시의 변경을 탐지할 뿐이다. 실제 법령 개정 여부나 숫자 추출을 자동 검증하지 않는다. 동적 페이지의 오탐, 차단, 누락 가능. 개별 공고·법령 원문 URL을 sources에 추가해 범위를 개선할 수 있다. 기존 ChatGPT 정책 감시 알림을 참고해 담당자가 원문을 대조하고 후보를 승인해야 한다. 승인 후 배포와 브라우저 데이터 로딩은 자동이다. 실제 데이터는 비어 있는 상태로 시작하며 임의의 숫자는 배포하지 않는다.

후보 필드: key (catalog에 있는 코드), scope (공급유형/지역/가구원수/공고 등 정확한 범위), value (숫자), unit, source (공식 원문 HTTPS), effective_from, effective_to (종료일 미포함, 없으면 생략), checked_on, status='verified', reviewer, evidence (근거 문구), conditions (적용조건). 기간 중복 시 배포 중단. 새 기준 추가 시 기존 기준의 effective_to도 함께 수정. 변경 이력은 policy.json history와 Git commit으로 관리한다. 공식 URL 형식 및 승인 필드 검증은 원문 내용의 진위 검증을 대체하지 않는다.

## 장애 대응
네트워크 실패/잘못된 JSON/버전 역행 시 마지막 정상 캐시 또는 내장 초기값 사용, 최신 여부 경고. 캐시가 없고 기준도 없으면 자동 계산하지 않는다. 잘못된 배포는 이전 규칙을 검토해 더 높은 버전으로 정정 배포한다. GitHub Actions 실행 로그에서 오류 확인. 실제 GitHub 계정 생성/배포, 티스토리 게시, 전체 RD 계산기 연결은 미실행.
