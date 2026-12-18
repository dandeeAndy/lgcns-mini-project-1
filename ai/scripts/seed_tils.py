"""시연용 TIL(`sample_tils.json`)을 AI 서비스의 색인 API로 넣거나 지운다.

    uv run python scripts/seed_tils.py            # 넣기. 다시 돌려도 조각 수가 같다
    uv run python scripts/seed_tils.py --delete   # Spring과 함께 시험하기 전에 지우기

루트 .env의 AI_INTERNAL_TOKEN을 헤더에 붙여 `POST /internal/index`와
`DELETE /internal/index/{postId}`를 부른다. 저장소 코드를 직접 부르지 않고 내부 API 계약을 지난다.
글과 회원 번호는 Spring이 만드는 번호와 겹치지 않게 900000번대를 쓴다.
"""

import argparse
import json
from pathlib import Path

import httpx

from til_ai.config import get_settings

SAMPLE_FILE = Path(__file__).with_name("sample_tils.json")


def main() -> int:
    parser = argparse.ArgumentParser(description="시연용 TIL을 색인하거나 지운다.")
    parser.add_argument("--base-url", default="http://localhost:8000", help="AI 서비스 주소")
    parser.add_argument("--delete", action="store_true", help="넣은 글의 조각을 지운다")
    args = parser.parse_args()

    token = get_settings().ai_internal_token.get_secret_value()
    if not token:
        print("루트 .env의 AI_INTERNAL_TOKEN이 비어 있습니다.")
        return 1

    posts = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))
    failed = 0
    with httpx.Client(
        base_url=args.base_url, headers={"X-Internal-Token": token}, timeout=30
    ) as client:
        for post in posts:
            if args.delete:
                res = client.delete(f"/internal/index/{post['postId']}")
            else:
                res = client.post("/internal/index", json=post)
            ids = f"postId={post['postId']} memberId={post['memberId']}"
            print(f"{res.status_code} {ids} {post['title']}")
            if res.status_code != 204:
                failed += 1
                print(f"    {res.text}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
