#!/bin/sh
# AI 서비스 Tool이 쓸 MariaDB 읽기 전용(SELECT) 계정을 만든다. (BE1)
# 계정 이름·비밀번호는 저장소에 쓰지 않고 루트 .env의 TIL_DB_READONLY_USERNAME / TIL_DB_READONLY_PASSWORD에서 받는다.
# Tool이 읽는 til_post, category 두 테이블만 SELECT를 준다(회원 테이블의 비밀번호 해시는 못 읽는다).
#
# 실행: Spring 서버를 한 번 켜서 테이블이 만들어진 뒤, 저장소 루트에서
#   docker compose up -d          (.env를 바꿨다면 컨테이너에 새 값이 들어가도록)
#   docker exec til-mariadb sh /scripts/grant-readonly.sh
# 여러 번 실행해도 결과가 같다.
set -eu

: "${TIL_DB_READONLY_USERNAME:?.env에 TIL_DB_READONLY_USERNAME을 넣어 주세요}"
: "${TIL_DB_READONLY_PASSWORD:?.env에 TIL_DB_READONLY_PASSWORD를 넣어 주세요}"
DB="${MARIADB_DATABASE:-til_db}"

# SQL 문자열 안의 작은따옴표를 '' 로 바꿔 값이 SQL을 깨뜨리지 않게 한다
esc() { printf "%s" "$1" | sed "s/'/''/g"; }
USER_ESC=$(esc "$TIL_DB_READONLY_USERNAME")
PASS_ESC=$(esc "$TIL_DB_READONLY_PASSWORD")

run_sql() { MYSQL_PWD="$MARIADB_ROOT_PASSWORD" mariadb -uroot "$@"; }

run_sql <<SQL
CREATE USER IF NOT EXISTS '${USER_ESC}'@'%' IDENTIFIED BY '${PASS_ESC}';
ALTER USER '${USER_ESC}'@'%' IDENTIFIED BY '${PASS_ESC}';
SQL

for table in til_post category; do
  exists=$(run_sql -N -e "SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA='${DB}' AND TABLE_NAME='${table}'")
  if [ "$exists" = "1" ]; then
    run_sql -e "GRANT SELECT ON \`${DB}\`.\`${table}\` TO '${USER_ESC}'@'%'"
    echo "SELECT 권한 부여: ${DB}.${table}"
  else
    echo "아직 ${DB}.${table} 테이블이 없습니다. Spring 서버를 켠 뒤 이 스크립트를 다시 실행하세요."
  fi
done
run_sql -e "FLUSH PRIVILEGES"
echo "읽기 전용 계정 준비 완료"
