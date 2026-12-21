"use client";

import { Button, ButtonLink } from "@/components/common/Button";
import { FormField, Input } from "@/components/common/Controls";
import { PasswordInput } from "@/components/common/PasswordInput";
import { AlertBanner, Toast } from "@/components/common/Feedback";
import { useState, type FormEvent } from "react";
import { findUsername, requestReset, confirmReset } from "@/lib/api/auth";
import { errorText } from "@/lib/api/client";
import { AuthShell } from "@/components/common/AuthShell";
import styles from "./auth.module.css";
import { passwordError } from "./validation";

export function RecoveryForm({ password = false }: { password?: boolean }) {
  const [step, setStep] = useState<"email" | "reset" | "found" | "done">("email");
  const [emailTouched, setEmailTouched] = useState(false);
  const [email, setEmail] = useState("");
  const [result, setResult] = useState({ maskedUsername: "", maskedEmail: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const emailInvalid = !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim()) || email.trim().length > 100;
  const emailError = emailTouched && emailInvalid ? "올바른 이메일 주소를 입력해 주세요." : "";
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    if (step === "email" && emailInvalid) { setEmailTouched(true); return; }
    const data = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      if (step === "reset") {
        const key = String(data.get("key")).trim();
        const value = String(data.get("password"));
        const invalidPassword = passwordError(value);
        if (invalidPassword) { setError(invalidPassword); return; }
        if (data.get("confirmation") !== value) {
          setError("비밀번호를 동일하게 입력하세요.");
          return;
        }
        await confirmReset(key, value);
        setStep("done");
      } else if (password) {
        await requestReset(email.trim());
        setStep("reset");
      } else {
        setResult(await findUsername(email.trim()));
        setStep("found");
      }
    } catch (failure) {
      setError(errorText(failure, "요청을 처리하지 못했어요. 다시 시도해 주세요."));
    } finally {
      setBusy(false);
    }
  }
  const title = step === "found" ? "아이디 찾기 결과" : step === "done" ? "비밀번호를 바꿨어요" :
    step === "reset" ? "비밀번호 재설정" : password ? "비밀번호 찾기" : "아이디 찾기";
  function backToEmail() {
    setError("");
    setStep("email");
  }
  return <AuthShell title={title} recovery={step === "email" || step === "reset"}
    back={step === "reset" && <button type="button" className={styles.back} aria-label="이메일 입력으로 돌아가기" disabled={busy} onClick={backToEmail}>
      <svg width="22" height="22" viewBox="0 0 512 512" aria-hidden="true">
        {/* Iconify: famicons:chevron-back (MIT) */}
        <path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="48" d="M328 112L184 256l144 144" />
      </svg>
    </button>}>
    {step === "done" || step === "found" ? <>
      {step === "found" && <Toast inline><strong>아이디 {result.maskedUsername}</strong><p>가입 이메일 {result.maskedEmail}</p></Toast>}
      <ButtonLink size="large" variant="primary" href="/login">로그인 화면으로</ButtonLink>
    </> : <>
      <form key={step} className={styles.form} onSubmit={submit} noValidate={step === "email"}>
        {step === "reset" ? <>
          <p className={styles.help}>보안키는 발급 후 30분 동안 유효해요. 비밀번호는 영문과 숫자 또는 특수문자를 포함한 8~20자로 입력하세요.</p>
          <FormField compact htmlFor="key" label="보안키">
            <Input id="key" name="key" required autoComplete="one-time-code" placeholder="이메일로 받은 보안키" />
          </FormField>
          {["password", "confirmation"].map(name => {
            const label = name === "password" ? "새 비밀번호" : "새 비밀번호 확인";
            return <FormField compact key={name} htmlFor={name} label={label}>
              <PasswordInput id={name} name={name} label={label} required minLength={8} maxLength={20} autoComplete="new-password" />
            </FormField>;
          })}
        </> : <FormField compact htmlFor="email" label="이메일" error={emailError || error}>
          <Input id="email" required type="email" autoComplete="email" placeholder="가입한 이메일을 입력하세요"
            aria-invalid={Boolean(emailError || error)} aria-describedby="email-error" onBlur={() => setEmailTouched(true)}
            value={email} onChange={event => { setEmail(event.target.value); setError(""); }} />
        </FormField>}
        {step === "reset" && error && <AlertBanner>{error}</AlertBanner>}
        <Button variant="primary" size="large" type="submit" disabled={busy}>
          {step === "reset" ? "비밀번호 바꾸기" : password ? "보안키 받기" : "아이디 찾기"}
        </Button>
      </form>
      {step === "reset" ? <Button variant="text" disabled={busy} onClick={backToEmail}>보안키 다시 받기</Button> :
        <><p className={styles.help}>{password ? "보안키는 발급 후 30분 동안 유효하며, 사용하면 만료돼요." : "입력한 이메일과 일치하는 계정의 아이디를 안내합니다."}</p>
          <ButtonLink variant="text" href="/login">로그인으로 돌아가기</ButtonLink></>}
    </>}
  </AuthShell>;
}
