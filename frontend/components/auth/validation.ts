export function passwordError(password: string): string | undefined {
  if (!password.trim()) return "비밀번호를 입력하세요.";
  if (password.length < 8 || password.length > 20) return "비밀번호는 8자 이상 20자 이하로 입력하세요.";
  if (!/^[\x20-\x7E]*$/.test(password)) return "비밀번호는 영문, 숫자, 특수문자만 쓸 수 있어요.";
  if (!/[A-Za-z]/.test(password) || !/[^A-Za-z]/.test(password)) {
    return "비밀번호는 영문과 함께 숫자나 특수문자를 1자 이상 넣어 주세요.";
  }
}
