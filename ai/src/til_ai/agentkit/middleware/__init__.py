"""`create_agent`에 끼우는 공통 미들웨어. 미들웨어 하나는 규칙 하나를 건다.

에이전트는 필요한 미들웨어만 골라 `middleware=[...]`에 넣는다. 목록의 앞쪽이 바깥쪽에서
감싸므로, `ProgressMiddleware`는 `ToolCallCheckMiddleware`보다 뒤에 둔다. 그래야 실행하지 않는
Tool 요청에 진행 표시가 나가지 않는다. 나머지는 순서와 상관없이 동작한다.
"""
